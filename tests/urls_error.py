from django.urls import path

from config.urls import urlpatterns as real_patterns


def boom(request):
    raise RuntimeError("private-detail")


urlpatterns = [path("boom/", boom), *real_patterns]
