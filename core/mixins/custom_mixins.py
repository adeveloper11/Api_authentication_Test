from rest_framework import generics, permissions, serializers, status
from rest_framework.response import Response
from django.http.response import HttpResponseBase
from django.utils.cache import cc_delim_re, patch_vary_headers
from django.conf import settings
from django.db.models import Q
from django.db import connection



#Debug
DEBUG = settings.DEBUG
#To managing all the crub operation

def get_generic_response(data, message, status=True, status_code = status.HTTP_200_ok, headers=None):
    if status_code == 204:
        status_code = 200

    response = {
        'status': status,
        'data':data,
        'message': message
    }
    response = Response(response)
    response.status_code = status_code
    if headers:
        response.headers = headers
    return response


class CrudRestApi(
    generics.ListCreateAPIView, generics.RetrieveUpdateAPIView, generics.DestroyAPIView
):
    Collection = None
    Project = None
    ProjectRender = None
    update_serializer_class = None
    disallowed_methods = []
    def get(self, request, *args, **kwargs):
        if "pk" in self.kwargs:
            return self.retrieve(request, *args, **kwargs)
        else:
            return self.list(request, *args, **kwargs)
    
    def get_queryset(self):
        if self.request.method in ["POST", "PUT", "PATCH", "DELETE"]:
            model = [Collection, Project, ProjectRender]
            if self.queryset.model in model:
                member = getattr(self.request, "member", None)
                organization = getattr(self.request, "organization", None)
                if member and organization:
                    lookup = Q()
                    if member.is_staff:
                        pass
                    elif member.role.is_owner or member.role.is_admin:
                        lookup = Q(owner_organization = organization)
                    else:
                        if model in [ProjectRender]:
                            lookup = Q(member = member)
                        else:
                            lookup = Q(created_by = member)
                    self.queryset = self.queryset.filter(lookup)
        
        return super().get_queryset()

    
    def get_serializer(self, *args, **kwargs):
        """ Return the serializer instance that should be used for 
        validating and deserializing input and serializing output"""

        if self.request.method == "PATCH" and self.update_serializer_class:
            serializer_class = self.update_serializer_class
        else:
            serializer_class = self.get_serializer_class()
        kwargs.setdefault("context", self.get_serializer_context())
        return serializer_class(*args, **kwargs)
    
    def finalize_response(self, request, response, *args, **kwargs):
        """ Returns the final response object
        """

        assert isinstance(response, HttpResponseBase), (
            "Expected a 'Response', 'HttpResponse' or 'HttpStreamingResponse' "
            "to be returned from the view, but recived a '%s'" % type(response)
        )
        if isinstance(response, Response):
            if not getattr(request, "accepted_renderer", None):
                neg = self.perform_content_negotiation(request, force=True)
                request.accepted_renderer, request.accepted_media_type = neg

            response.accpted_renderer = request.accepted_renderer
            response.accepted_renderer_context = self.get_renderer_contect()
        
        vary_headers = self.headers.pop("vary", None)
        if vary_headers != None:
            patch_vary_headers(response, cc_delim_re.split(vary_headers))

        for key,Value in self.headers.items():
            response[key] = Value
        
        if DEBUG:
            print(
                "Total Number of SQL quaries for this API : ",
                  str(request.path),
                  len(connection.queries),
                )

        return response
    
    def put(self, request, *args, **kwargs):
        if self.disallowed_methods:
            if request.method in self.disallowed_methods:
                raise serializers.ValidationError("Put method is not allowed")
    
        return super().put(request, *args, **kwargs)
    
    def patch(self, request, *args, **kwargs):
        if self.disallowed_methods:
            if request.methods in self.disallowed_methods:
                raise serializers.ValidationError("Patch method is not allowed.")
        return super().patch(request, *args, **kwargs)
    
    def post(self, request, *args, **kwargs):
        if self.disallowed_methods:
            if request.methods in self.disallowed_methods:
                raise serializers.ValidationError("Post method is not allowed.")
        return super().patch(request, *args, **kwargs)    
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data = request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        response = get_generic_response(
            serializer.data, "",status_code=status.HTTP_201_CREATED, headers=headers
        )
        return response
    
    def destroy(self, request, *args, **kwargs):
        # Most of the changes are done inside this function only/
        if self.disallowed_methods:
            if request.method in self.disallowed_methods:
                raise serializers.ValidationError("Delete method is not allowed.")
        instance = super().get_object()
        is_instance_creater_admin_owner = None
        if hasattr(instance, "created_by"):
            is_instance_creater_admin_owner = (
                (instance.created_by == request.member)
                (request.membee.role.is_admin)
                (request.member.role.is_owner)
            )
        if hasattr(instance, "owner_organization"):
            is_instance_same_org = instance.owner_organization == request.organization
        is_deleted = False
        if instance._meta.model.__name__ == "RoomsV3":
            return Response(
                {
                    "status": False,
                    "data": {},
                    "message": "You have no permission to delete this room.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        if instance._meta.model.__name__ == "TextureV3":
            if (is_instance_same_org and is_instance_creater_admin_owner):
                respponse_message = {}
                render_obj = Renders.objects.filter(
                    texture__in=[instance.id],status=2)
                if not render_obj:
                    texture_trash_obj = Trash.objects.filter(texture=instance).first()
                    if instance.is_map:
                        if texture_trash_obj:
                            texture_trash_obj.name = (instance.name,)
                            texture_trash_obj.model_type = (Trash.MODEL_TYPE.UPLOADS,)
                            texture_trash_obj.created_by_id = (
                                instance.created_by.user.id,
                            )
                            texture_trash_obj.deleted_by = (request.user,)
                            texture_trash_obj.created_by_member = (request.member,)
                            texture_trash_obj.deleted_by_member = (request.member,)
                            texture_trash_obj.organization = (request.organization,)
                            texture_trash_obj.save()
                        else:
                            Trash.objects.create(
                                texture=instance,
                                name=instance.name,
                                model_type=Trash.MODEL_TYPE.UPLOADS,
                                created_by_id=instance.created_by.user.id,
                                deleted_by=request.user,
                                created_by_member=request.member,
                                deleted_by_member=request.member,
                                organization=request.organization,
                                thumb = instance.thumbnail.name,
                            )
                    else:
                        if texture_trash_obj:
                            texture_trash_obj.name = instance.name
                            texture_trash_obj.model_type = Trash.MODEL_TYPE.UPLOADS
                            texture_trash_obj.created_by_id = instance.created_by.user.id
                            texture_trash_obj.deleted_by = request.user
                            texture_trash_obj.created_by_member = request.member
                            texture_trash_obj.deleted_by_member = request.member
                            texture_trash_obj.organization = request.organization
                            texture_trash_obj.save()
                        else:
                            Trash.objects.create(
                                texture=instance,
                                name=instance.name,
                                model_type=Trash.MODEL_TYPE.UPLOADS,
                                created_by_id=instance.created_by.user.id,
                                deleted_by=request.user,
                                created_by_member=request.member,
                                deleted_by_member=request.member,
                                organization=request.organization,
                                thumb = instance.thumbnail.name,
                            )
                    instance.is_removed = True
                    isinstance.save()
                    texture_content = ContentType.objects.get_for_model(TextureV3)
                    RecentFiles.objects.filter(
                        object_id=instance.id, content_type=texture_content
                    ).delete()
                    is_deleted = True
                else:
                    return Response(
                        {
                            "status": False,
                            "data": {},
                            "message": "This texture is in use in some renders. Cannot delete.",
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )
        
        if isinstance._meta.model.__name__ == "Layout":
            return Response(
                {
                    "status": False,
                    "data": {},
                    "message": "You have no permission to delete this layout.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        
        if instance.meta.model.__name__ not in ["TextureV3", "RoomsV3", "Layout"]:
            instance.delete()
            is_deleted = True

        if is_deleted:
            return get_generic_response(
                data={},
                message="Deleted successfully.",
                status_code=status.HTTP_200_OK,
            )
        else:
            return get_generic_response(
                data={},
                message="You do not have permission to delete this object.",
                status=False,
                status_code=status.HTTP_403_FORBIDDEN,
            )
    
