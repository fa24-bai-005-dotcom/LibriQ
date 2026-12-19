"""Local media extraction for TruthLens AI.

Extraction/classification is a text-screening aid only. It does not establish
media authenticity or independently verify factual claims.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Any

IMAGE_EXT = {'.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tif', '.tiff'}
AUDIO_EXT = {'.wav', '.mp3', '.m4a', '.ogg', '.flac', '.aac'}
VIDEO_EXT = {'.mp4', '.mov', '.mkv', '.webm', '.avi', '.m4v'}
MAX_EXTRACTED_CHARS = 100_000
_WHISPER_LOCK = threading.Lock()
_WHISPER_MODEL = None
_WHISPER_MODEL_NAME = None


def _find_executable(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    if name.lower() == 'tesseract' and os.name == 'nt':
        candidates = [
            Path(os.environ.get('ProgramFiles', r'C:\Program Files')) / 'Tesseract-OCR' / 'tesseract.exe',
            Path(os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)')) / 'Tesseract-OCR' / 'tesseract.exe',
        ]
        for candidate in candidates:
            if candidate.is_file():
                return str(candidate)
    return None


def _get_ocr():
    from PIL import Image, ImageOps
    import pytesseract
    executable = _find_executable('tesseract')
    if executable:
        pytesseract.pytesseract.tesseract_cmd = executable
    if not executable:
        raise RuntimeError('Tesseract executable was not found. Install Tesseract OCR and add it to PATH.')
    return Image, ImageOps, pytesseract


def _ocr_pil_image(image: Any) -> str:
    Image, ImageOps, pytesseract = _get_ocr()
    image = ImageOps.exif_transpose(image).convert('RGB')
    # Bound OCR memory/time on unusually large images while preserving readable text.
    max_side = 3000
    if max(image.size) > max_side:
        image.thumbnail((max_side, max_side))
    # PSM 6 is a useful general-purpose setting for document/news screenshots.
    return pytesseract.image_to_string(image, lang='eng', config='--oem 3 --psm 6').strip()


def extract_image_text(path: Path) -> dict:
    try:
        Image, _, _ = _get_ocr()
        with Image.open(path) as image:
            text = _ocr_pil_image(image)
        return {
            'status': 'completed' if text else 'no_text_found',
            'text': text,
            'engine': 'Tesseract OCR (English)',
            'notice': 'OCR extracts visible text; it does not establish whether an image is authentic.',
        }
    except ImportError as exc:
        return {'status': 'dependency_missing', 'required': 'Pillow and pytesseract', 'detail': str(exc)}
    except Exception as exc:
        return {'status': 'error', 'detail': f'{type(exc).__name__}: {str(exc)[:300]}'}


def _get_whisper_model():
    global _WHISPER_MODEL, _WHISPER_MODEL_NAME
    from faster_whisper import WhisperModel
    model_name = os.getenv('TRUTHLENS_WHISPER_MODEL', 'base.en')
    with _WHISPER_LOCK:
        if _WHISPER_MODEL is None or _WHISPER_MODEL_NAME != model_name:
            # CPU/int8 is a practical default for a local Windows laptop.
            _WHISPER_MODEL = WhisperModel(model_name, device='cpu', compute_type='int8')
            _WHISPER_MODEL_NAME = model_name
    return _WHISPER_MODEL, model_name


def transcribe_audio(path: Path, language: str = 'auto') -> dict:
    try:
        model, model_name = _get_whisper_model()
        segments, info = model.transcribe(
            str(path), language='en', vad_filter=True, beam_size=3,
            condition_on_previous_text=False,
        )
        parts = []
        for segment in segments:
            value = segment.text.strip()
            if value:
                parts.append({
                    'start': round(float(segment.start), 2),
                    'end': round(float(segment.end), 2),
                    'text': value,
                })
        text = ' '.join(part['text'] for part in parts).strip()[:MAX_EXTRACTED_CHARS]
        return {
            'status': 'completed' if text else 'no_speech_detected',
            'language_detected': info.language,
            'language_probability': round(float(info.language_probability), 3),
            'segments': parts,
            'text': text,
            'engine': f'faster-whisper {model_name} / CPU int8',
            'notice': 'Transcription is not speaker verification or audio deepfake detection.',
        }
    except ImportError:
        return {'status': 'dependency_missing', 'required': 'faster-whisper (install backend/requirements-media.txt)'}
    except Exception as exc:
        return {'status': 'error', 'detail': f'{type(exc).__name__}: {str(exc)[:300]}'}


def _extract_video_frames(path: Path, max_frames: int = 12) -> dict:
    try:
        import cv2
    except ImportError:
        return {'status': 'dependency_missing', 'required': 'opencv-python-headless'}

    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        return {'status': 'error', 'detail': 'Could not open video; check its codec and file integrity.'}

    fps = float(capture.get(cv2.CAP_PROP_FPS) or 0)
    total = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    duration = (total / fps) if fps > 0 else 0.0
    sample_count = min(max_frames, max(1, total))
    frames = []
    extracted_text = []
    ocr_available = True
    try:
        for index in range(sample_count):
            position = int(index * (total - 1) / max(1, sample_count - 1))
            capture.set(cv2.CAP_PROP_POS_FRAMES, position)
            ok, frame = capture.read()
            if not ok:
                continue
            stamp = position / fps if fps > 0 else 0.0
            frame_info = {
                'timestamp_seconds': round(stamp, 2),
                'width': int(frame.shape[1]),
                'height': int(frame.shape[0]),
            }
            try:
                from PIL import Image
                import pytesseract
                executable = _find_executable('tesseract')
                if executable:
                    pytesseract.pytesseract.tesseract_cmd = executable
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                text = pytesseract.image_to_string(Image.fromarray(rgb), lang='eng', config='--oem 3 --psm 6').strip()
                if text:
                    frame_info['ocr_text'] = text[:4000]
                    extracted_text.append(f'[Video frame {stamp:.2f}s] {text}')
            except ImportError:
                ocr_available = False
            except Exception as exc:
                frame_info['ocr_warning'] = f'{type(exc).__name__}: {str(exc)[:120]}'
            frames.append(frame_info)
    finally:
        capture.release()

    return {
        'status': 'completed',
        'duration_seconds': round(duration, 2),
        'fps': round(fps, 2),
        'frame_count': total,
        'sampled_frames': frames,
        'ocr_status': 'completed' if extracted_text else ('no_text_found' if ocr_available else 'dependency_missing'),
        'text': '\n'.join(extracted_text)[:MAX_EXTRACTED_CHARS],
    }


def _extract_video_audio(path: Path) -> dict:
    ffmpeg = _find_executable('ffmpeg')
    if not ffmpeg:
        return {'status': 'dependency_missing', 'required': 'FFmpeg executable'}
    with tempfile.TemporaryDirectory(prefix='truthlens_audio_') as tmp:
        audio = Path(tmp) / 'audio.wav'
        command = [ffmpeg, '-hide_banner', '-loglevel', 'error', '-y', '-i', str(path),
                   '-vn', '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', str(audio)]
        proc = subprocess.run(command, capture_output=True, text=True, timeout=300)
        if proc.returncode != 0 or not audio.exists() or audio.stat().st_size == 0:
            return {'status': 'no_audio_track', 'detail': (proc.stderr or 'FFmpeg could not extract an audio track.')[-500:]}
        return transcribe_audio(audio, 'en')


def analyze_video(path: Path, language: str = 'auto') -> dict:
    frames = _extract_video_frames(path)
    audio = _extract_video_audio(path)
    text_parts = []
    if frames.get('text'):
        text_parts.append(frames['text'])
    if audio.get('text'):
        text_parts.append('[Video audio transcript]\n' + audio['text'])
    return {
        **{k: v for k, v in frames.items() if k != 'text'},
        'audio': audio,
        'text': '\n\n'.join(text_parts)[:MAX_EXTRACTED_CHARS],
        'notice': 'Sampled-frame OCR and audio transcription are screening aids, not proof of video manipulation or authenticity.',
    }


def extract_pdf_text(path: Path) -> dict:
    try:
        import fitz
    except ImportError:
        return {'status': 'dependency_missing', 'required': 'PyMuPDF (install backend/requirements-media.txt)'}

    try:
        document = fitz.open(path)
        page_texts = []
        ocr_pages = []
        ocr_needed = False
        ocr_available = True
        for page_index, page in enumerate(document):
            page_text = page.get_text('text').strip()
            # OCR scanned/image-only pages when the native text layer is empty/sparse.
            if len(page_text) < 35:
                ocr_needed = True
                try:
                    pixmap = page.get_pixmap(matrix=fitz.Matrix(1.7, 1.7), alpha=False)
                    from PIL import Image
                    import pytesseract
                    executable = _find_executable('tesseract')
                    if executable:
                        pytesseract.pytesseract.tesseract_cmd = executable
                    from io import BytesIO
                    image = Image.open(BytesIO(pixmap.tobytes('png')))
                    ocr_text = pytesseract.image_to_string(image, lang='eng', config='--oem 3 --psm 6').strip()
                    if ocr_text:
                        page_text = ocr_text
                        ocr_pages.append(page_index + 1)
                except ImportError:
                    ocr_available = False
                except Exception:
                    # Keep any native text and report OCR limitations separately.
                    ocr_available = False
            if page_text:
                page_texts.append(f'[Page {page_index + 1}]\n{page_text}')
        page_count = len(document)
        document.close()
        text = '\n\n'.join(page_texts)[:MAX_EXTRACTED_CHARS]
        return {
            'status': 'completed' if text else 'no_text_found',
            'text': text,
            'pages': page_count,
            'ocr_pages': ocr_pages,
            'ocr_status': ('completed' if ocr_pages else 'dependency_missing' if ocr_needed and not ocr_available else 'not_needed' if not ocr_needed else 'no_text_found'),
            'engine': 'PyMuPDF text extraction with Tesseract OCR fallback for scanned pages',
            'notice': 'PDF text extraction does not verify the accuracy or authenticity of document contents.',
        }
    except Exception as exc:
        return {'status': 'error', 'detail': f'{type(exc).__name__}: {str(exc)[:300]}'}


def _read_text_file(path: Path) -> str:
    raw = path.read_bytes()
    for encoding in ('utf-8-sig', 'utf-8', 'cp1252', 'latin-1'):
        try:
            return raw.decode(encoding)[:MAX_EXTRACTED_CHARS]
        except UnicodeDecodeError:
            continue
    return raw.decode('utf-8', errors='replace')[:MAX_EXTRACTED_CHARS]


def process_upload(path: Path, language: str = 'auto') -> dict:
    ext = path.suffix.lower()
    if ext in IMAGE_EXT:
        return {'input_type': 'image', 'extraction': extract_image_text(path)}
    if ext in AUDIO_EXT:
        return {'input_type': 'audio', 'extraction': transcribe_audio(path, language)}
    if ext in VIDEO_EXT:
        return {'input_type': 'video', 'extraction': analyze_video(path, language)}
    if ext == '.pdf':
        return {'input_type': 'document', 'extraction': extract_pdf_text(path)}
    if ext in {'.txt', '.md', '.csv'}:
        try:
            text = _read_text_file(path)
            return {'input_type': 'text_file' if ext != '.csv' else 'spreadsheet_text',
                    'extraction': {'status': 'completed' if text.strip() else 'no_text_found',
                                   'text': text, 'engine': 'Local text decoding'}}
        except Exception as exc:
            return {'input_type': 'document', 'extraction': {'status': 'error', 'detail': f'{type(exc).__name__}: {str(exc)[:300]}'}}
    return {'input_type': 'document', 'extraction': {'status': 'unsupported', 'detail': f'Unsupported file type: {ext or "unknown"}'}}
