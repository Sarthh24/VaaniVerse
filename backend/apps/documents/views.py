from rest_framework import generics, permissions, parsers, status
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from django.shortcuts import get_object_or_404
from django.db.models import Q
import os
import re
from .models import Document, DocumentText
from .serializers import DocumentSerializer, DocumentUploadSerializer

try:
	from langdetect import detect_langs  # type: ignore
except Exception:  # pragma: no cover
	detect_langs = None  # graceful fallback

try:
	from PIL import Image  # type: ignore
	import pytesseract  # type: ignore
except Exception:  # pragma: no cover
	Image = None
	pytesseract = None

try:
	from pdf2image import convert_from_path, convert_from_bytes  # type: ignore
except Exception:  # pragma: no cover
	convert_from_path = None
	convert_from_bytes = None

try:
	import fitz  # PyMuPDF
except Exception:  # pragma: no cover
	fitz = None

# Translation and Summarization imports
try:
	from transformers import pipeline, AutoTokenizer, AutoModelForSeq2SeqLM
	from transformers import MBartForConditionalGeneration, MBart50TokenizerFast
	TRANSFORMERS_AVAILABLE = True
except Exception:  # pragma: no cover
	pipeline = None
	AutoTokenizer = None
	AutoModelForSeq2SeqLM = None
	MBartForConditionalGeneration = None
	MBart50TokenizerFast = None
	TRANSFORMERS_AVAILABLE = False


class DocumentListCreateView(generics.ListCreateAPIView):
	permission_classes = [permissions.IsAuthenticated]
	parser_classes = [parsers.MultiPartParser, parsers.FormParser]

	def get_queryset(self):
		return Document.objects.filter(owner=self.request.user)

	def get_serializer_class(self):
		if self.request.method == "POST":
			return DocumentUploadSerializer
		return DocumentSerializer

	def create(self, request, *args, **kwargs):
		"""Custom create to handle additional fields and return full document payload."""
		upload_serializer = self.get_serializer(data=request.data)
		upload_serializer.is_valid(raise_exception=True)
		file_obj = upload_serializer.validated_data["file"]
		name = getattr(file_obj, "name", "document")
		size = getattr(file_obj, "size", 0)
		ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
		doc = Document.objects.create(
			owner=request.user,
			file=file_obj,
			name=name,
			size=size,
			type=ext,
		)
		DocumentText.objects.get_or_create(document=doc)
		output = DocumentSerializer(doc, context={"request": request}).data
		return Response(output, status=status.HTTP_201_CREATED)


class DocumentDetailView(generics.RetrieveAPIView):
	serializer_class = DocumentSerializer
	permission_classes = [permissions.IsAuthenticated]

	def get_queryset(self):
		return Document.objects.filter(owner=self.request.user)


def _detect_languages(text: str):
	langs = []
	if not text or not text.strip():
		return langs
	# Try langdetect first
	if detect_langs:
		try:
			detected = detect_langs(text)
			for l in detected[:3]:
				langs.append({"code": str(l.lang), "confidence": float(l.prob)})
		except Exception as e:
			pass
	
	# Fallback: simple detection based on common patterns
	if not langs:
		text_lower = text.lower()
		# Simple heuristics
		if any(c in text_lower for c in ['à', 'é', 'è', 'ê', 'ç']):
			langs.append({"code": "fr", "confidence": 0.7})
		elif any(c in text_lower for c in ['ñ', 'á', 'é', 'í', 'ó', 'ú', '¿', '¡']):
			langs.append({"code": "es", "confidence": 0.7})
		elif any(ord(c) >= 0x0900 and ord(c) <= 0x097F for c in text):
			langs.append({"code": "hi", "confidence": 0.7})
		elif any(ord(c) >= 0x4E00 and ord(c) <= 0x9FFF for c in text):
			langs.append({"code": "zh", "confidence": 0.7})
		else:
			# Default to English if we can't detect
			langs.append({"code": "en", "confidence": 0.5})
	
	return langs


def _ocr_image_path(path: str) -> str:
	if not (Image and pytesseract):
		return ""
	try:
		img = Image.open(path)
		return pytesseract.image_to_string(img) or ""
	except Exception:
		return ""


def _pdf_text_pymupdf(path: str) -> str:
	if not fitz:
		return ""
	try:
		doc = fitz.open(path)
		parts = []
		for page in doc:
			parts.append(page.get_text("text"))
		return "\n".join(parts).strip()
	except Exception:
		return ""


def _ocr_pdf(path: str) -> str:
	if not (pytesseract and (convert_from_path or convert_from_bytes)):
		return ""
	try:
		poppler_path = os.getenv("POPPLER_PATH")  # optional
		pages = []
		if convert_from_path:
			pages = convert_from_path(path, first_page=1, last_page=5, dpi=200, poppler_path=poppler_path)  # limit pages
		text_parts = []
		for p in pages[:5]:
			text_parts.append(pytesseract.image_to_string(p) or "")
		return "\n".join(text_parts).strip()
	except Exception:
		return ""


def _translate_text(text: str, src: str, tgt: str) -> str:
	"""
	Translate text from source language to target language.
	Uses mBART-50 model for multilingual translation with fallbacks.
	"""
	if not text:
		return ""
	if not tgt or src == tgt:
		return text
	
	# Map language codes to mBART-50 codes
	mbart_lang_map = {
		'en': 'en_XX', 'es': 'es_XX', 'fr': 'fr_XX', 'de': 'de_DE',
		'hi': 'hi_IN', 'zh': 'zh_CN', 'ja': 'ja_XX', 'ko': 'ko_KR',
		'ar': 'ar_AR', 'ru': 'ru_RU', 'it': 'it_IT', 'pt': 'pt_XX',
		'nl': 'nl_XX', 'tr': 'tr_TR', 'pl': 'pl_PL', 'sv': 'sv_SE',
		'vi': 'vi_VN', 'th': 'th_TH', 'id': 'id_ID', 'ms': 'ms_MY',
		'cs': 'cs_CZ', 'ro': 'ro_RO', 'fi': 'fi_FI', 'hu': 'hu_HU',
		'uk': 'uk_UA', 'el': 'el_GR', 'bg': 'bg_BG', 'hr': 'hr_HR',
		'sr': 'sr_RS', 'sk': 'sk_SK', 'sl': 'sl_SI', 'et': 'et_EE',
		'lv': 'lv_LV', 'lt': 'lt_LT', 'fa': 'fa_IR', 'he': 'he_IL',
		'ur': 'ur_PK', 'bn': 'bn_IN', 'ta': 'ta_IN', 'te': 'te_IN',
		'ml': 'ml_IN', 'mr': 'mr_IN', 'gu': 'gu_IN', 'kn': 'kn_IN',
		'pa': 'pa_IN', 'ne': 'ne_NP', 'si': 'si_LK', 'my': 'my_MM',
		'ka': 'ka_GE', 'am': 'am_ET', 'km': 'km_KH', 'lo': 'lo_LA',
	}
	
	src_code = mbart_lang_map.get(src, 'en_XX')
	tgt_code = mbart_lang_map.get(tgt, 'en_XX')
	
	# Try mBART-50 translation first (supports 50 languages)
	if TRANSFORMERS_AVAILABLE and MBartForConditionalGeneration and MBart50TokenizerFast:
		try:
			model_name = "facebook/mbart-large-50-many-to-many-mmt"
			tokenizer = MBart50TokenizerFast.from_pretrained(model_name)
			model = MBartForConditionalGeneration.from_pretrained(model_name)
			
			# Handle long text by splitting into chunks
			max_length = 512
			if len(text) > max_length:
				# Split text into sentences and process in chunks
				sentences = re.split(r'(?<=[.!?])\s+', text)
				chunks = []
				current_chunk = ""
				
				for sentence in sentences:
					if len(current_chunk) + len(sentence) < max_length:
						current_chunk += sentence + " "
					else:
						if current_chunk:
							chunks.append(current_chunk.strip())
						current_chunk = sentence + " "
				if current_chunk:
					chunks.append(current_chunk.strip())
				
				translated_chunks = []
				for chunk in chunks[:10]:  # Limit to 10 chunks
					tokenizer.src_lang = src_code
					encoded = tokenizer(chunk, return_tensors="pt", truncation=True, max_length=max_length)
					
					generated_tokens = model.generate(
						**encoded,
						forced_bos_token_id=tokenizer.lang_code_to_id[tgt_code],
						max_length=max_length,
						num_beams=4,
						early_stopping=True
					)
					
					translated_chunk = tokenizer.batch_decode(generated_tokens, skip_special_tokens=True)[0]
					translated_chunks.append(translated_chunk)
				
				return " ".join(translated_chunks)
			else:
				# Single chunk translation
				tokenizer.src_lang = src_code
				encoded = tokenizer(text, return_tensors="pt", truncation=True, max_length=max_length)
				
				generated_tokens = model.generate(
					**encoded,
					forced_bos_token_id=tokenizer.lang_code_to_id[tgt_code],
					max_length=max_length,
					num_beams=4,
					early_stopping=True
				)
				
				translated = tokenizer.batch_decode(generated_tokens, skip_special_tokens=True)[0]
				return translated
		except Exception as e:
			# Fallback to Helsinki-NLP models
			try:
				if pipeline:
					# Try Helsinki-NLP translation models with chunking for long inputs
					model_name = f"Helsinki-NLP/opus-mt-{src}-{tgt}"
					translator = pipeline("translation", model=model_name)
					# Soft chunk on sentence boundaries; fall back to fixed-size slices
					MAX_LEN = 400
					if len(text) > MAX_LEN:
						sentences = re.split(r'(?<=[.!?。！？])\s+', text)
						chunks = []
						buf = ""
						for s in sentences:
							if len(buf) + len(s) <= MAX_LEN:
								buf += (s + " ")
							else:
								if buf:
									chunks.append(buf.strip())
								buf = s + " "
						if buf:
							chunks.append(buf.strip())
						if not chunks:
							chunks = [text[i:i+MAX_LEN] for i in range(0, len(text), MAX_LEN)]
						outputs = translator(chunks, max_length=MAX_LEN)
						return " ".join(o['translation_text'] for o in outputs)
					else:
						result = translator(text, max_length=MAX_LEN)
						return result[0]['translation_text']
			except Exception:
				# If specific model not available, try reverse direction
				try:
					if pipeline:
						model_name = f"Helsinki-NLP/opus-mt-{tgt}-{src}"
						translator = pipeline("translation", model=model_name, max_length=512)
						# This won't work for reverse, skip
						pass
				except Exception:
					pass
	
	# Final fallback: return original text with note
	return f"[Translation from {src} to {tgt} not available] {text}"


def _summarize_text(text: str, max_sentences: int = 3, min_length: int = 30, max_length: int = 200) -> str:
	"""
	Summarize text using extractive or abstractive methods.
	First tries abstractive summarization with mT5, falls back to extractive.
	"""
	if not text:
		return ""
	
	# Try abstractive summarization first
	if TRANSFORMERS_AVAILABLE and pipeline:
		try:
			# Use multilingual T5 model for summarization
			summarizer = pipeline(
				"summarization",
				model="google/mt5-small",  # Using smaller model for faster processing
				tokenizer="google/mt5-small",
				framework="pt"
			)
			
			# Split text into chunks if too long
			max_chunk_length = 512
			if len(text) <= max_chunk_length:
				result = summarizer(
					text,
					max_length=max_length,
					min_length=min_length,
					do_sample=False
				)
				return result[0]['summary_text']
			else:
				# Handle long text by summarizing chunks
				chunks = []
				sentences = re.split(r'(?<=[.!?])\s+', text)
				current_chunk = ""
				
				for sentence in sentences:
					if len(current_chunk) + len(sentence) < max_chunk_length:
						current_chunk += sentence + " "
					else:
						if current_chunk:
							chunks.append(current_chunk.strip())
						current_chunk = sentence + " "
				if current_chunk:
					chunks.append(current_chunk.strip())
				
				summaries = []
				for chunk in chunks[:5]:  # Limit to 5 chunks
					try:
						result = summarizer(
							chunk,
							max_length=max(max_length // len(chunks), 50),
							min_length=min(min_length // len(chunks), 20),
							do_sample=False
						)
						summaries.append(result[0]['summary_text'])
					except Exception:
						# If summarization fails for a chunk, skip it
						continue
				
				if summaries:
					return " ".join(summaries)
		except Exception as e:
			# Fallback to extractive summarization
			pass
	
	# Fallback to improved extractive summarization
	sentences = re.split(r"(?<=[.!?])\s+", text)
	
	# Filter out very short sentences
	sentences = [s.strip() for s in sentences if len(s.strip()) > 20]
	
	# Take first N sentences or until we reach max_length
	summary_parts = []
	total_length = 0
	for sentence in sentences[:max_sentences * 2]:
		if total_length + len(sentence) <= max_length:
			summary_parts.append(sentence)
			total_length += len(sentence)
		else:
			break
	
	if summary_parts:
		return " ".join(summary_parts).strip()
	
	# Final fallback
	if sentences:
		return " ".join(sentences[:max_sentences]).strip()
	
	return text[:max_length] if len(text) > max_length else text


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def process_document(request, pk: int):
	"""
	Step 1: OCR (if needed) -> language detection
	Enhanced to show detected language information
	"""
	doc = get_object_or_404(Document, pk=pk, owner=request.user)
	text_obj, _ = DocumentText.objects.get_or_create(document=doc)
	
	doc.status = "processing"
	doc.save(update_fields=["status"])

	# 1) OCR if empty
	if not text_obj.text:
		if doc.type in {"jpg", "jpeg", "png"}:
			text_obj.text = _ocr_image_path(doc.file.path)
		elif doc.type == "pdf":
			text_obj.text = _pdf_text_pymupdf(doc.file.path) or _ocr_pdf(doc.file.path)
		if not text_obj.text:
			text_obj.text = "No text extracted from document."
		text_obj.save()

	# 2) Detect language (with fallback)
	langs = _detect_languages(text_obj.text)
	doc.languages = langs
	doc.status = "processed"
	doc.save(update_fields=["languages", "status", "updated_at"])

	return Response(DocumentSerializer(doc).data, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def translate_document(request, pk: int):
	"""
	Step 2: Translation -> Summarization (after language detection)
	Enhanced workflow: Detect -> Translate -> Summarize
	"""
	target_lang = (request.query_params.get("target_lang") or "en").lower()
	doc = get_object_or_404(Document, pk=pk, owner=request.user)
	text_obj, _ = DocumentText.objects.get_or_create(document=doc)

	if not text_obj.text or text_obj.text == "No text extracted from document.":
		return Response({"error": "Document has no text to translate"}, status=status.HTTP_400_BAD_REQUEST)

	# Get source language from detected languages
	src_lang = doc.languages[0]["code"] if doc.languages else "en"
	
	doc.status = "processing"
	doc.save(update_fields=["status"])

	try:
		# Step 1: Translate
		text_obj.translated_text = _translate_text(text_obj.text, src_lang, target_lang)

		# Step 2: Summarize the translated text
		base_for_summary = text_obj.translated_text or text_obj.text
		text_obj.summary = _summarize_text(
			base_for_summary,
			max_sentences=5,
			min_length=50,
			max_length=250
		)
		
		text_obj.save(update_fields=["translated_text", "summary", "updated_at"])
		
		doc.status = "processed"
		doc.save(update_fields=["status"])
	except Exception as e:
		doc.status = "failed"
		doc.save(update_fields=["status"])
		return Response(
			{"error": f"Processing failed: {str(e)}"}, 
			status=status.HTTP_500_INTERNAL_SERVER_ERROR
		)

	return Response(DocumentSerializer(doc).data, status=status.HTTP_200_OK)


@api_view(["GET"]) 
@permission_classes([permissions.IsAuthenticated])
def search_documents(request):
	q = (request.GET.get("q") or "").strip()
	if not q:
		return Response({"results": []})
	queryset = Document.objects.filter(owner=request.user).filter(
		Q(name__icontains=q) | Q(text__text__icontains=q)
	).order_by("-created_at")[:50]
	data = DocumentSerializer(queryset, many=True).data
	return Response({"results": data})
