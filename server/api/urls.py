from django.urls import path
from . import views

urlpatterns = [
    path('signup/', views.signup),
    path('login/', views.login),
    #folders
    path('create-folder/', views.create_folder),
    path("get-folders/", views.get_folders),
    path('delete-folder/', views.delete_folder),
    path('rename-folder/', views.rename_folder),
    #file
    path('upload-file/', views.upload_file),
    path('get-files/', views.get_files),
    path('delete-file/', views.delete_file),
    path('rename-file/', views.rename_file),
    #share
    path('share-folder/', views.share_folder),
    path('share-file/', views.share_file),
    path("serve-file/", views.serve_file),
    path('get-shared-items/', views.get_shared_items),
    path('get-shared-folders/', views.get_shared_folder_content),
    path('get-shared-file/', views.get_shared_file),
    path('delete-shared-folder/', views.delete_shared_folder),
    path('rename-shared-file/', views.rename_shared_file),
    # rag bot
    path('rag-chat/', views.rag_chat)

]
