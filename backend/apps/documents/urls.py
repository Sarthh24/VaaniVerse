from django.urls import path
from .views import DocumentListCreateView, DocumentDetailView, search_documents, process_document, translate_document

urlpatterns = [
	path("", DocumentListCreateView.as_view(), name="documents_list_create"),
	path("search/", search_documents, name="documents_search"),
	path("<int:pk>/", DocumentDetailView.as_view(), name="documents_detail"),
	path("<int:pk>/process/", process_document, name="documents_process"),
	path("<int:pk>/translate/", translate_document, name="documents_translate"),
]
