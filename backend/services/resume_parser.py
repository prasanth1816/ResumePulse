import io
import pymupdf as fitz      # PyMuPDf for pdf parser
import pdfplumber   # in case of fallback we use pdfplumber

import magic       # used to check file type ! (should be in supported_extensions type)

from  typing import Tuple,Optional

from docx import Document

from backend.utils.file_utils import (
    FileParsingError,
    FileUploadError,
    TextExtractionError,
    FileValidationError,
    log_info,
    log_warning,
    log_error,
    with_fallback
)

from backend.core.config import(
    MAX_ACCEPTABLE_FILE_SIZE_MB,
    MAX_FILE_SIZE_BYTES,
    SUPPORTED_MIME_TYPES,
    SUPPORTED_EXTENSIONS
)

def validate_file(file_data:bytes,file_name :str)-> Tuple[bool,str,Optional[str]]:  # (is_valid , msg, file_type)

    file_size_bytes = len(file_data)

    if(file_size_bytes > MAX_FILE_SIZE_BYTES):
        file_size_mb =round(file_size_bytes / (1024 * 1024),2)
        return False,(f'File Size is {file_size_mb} exceeds the max_file size {MAX_ACCEPTABLE_FILE_SIZE_MB}MB Please Upload a smaller file or compress your resume and reupload it.'),None

    
    if file_size_bytes == 0:
        return False, 'Uploaded file is Empty, Please check your file and Try again', None


    try:
        mime_type = magic.from_buffer(file_data,mime = True)
    except Exception as e :
        return False,f"Error in determining the file type : {e}",None


    if mime_type not in SUPPORTED_MIME_TYPES:

        supported_types = ', '.join(SUPPORTED_MIME_TYPES.values()).upper()
        return False, (f"Unsupported file type: {mime_type}. "f"Please upload a file in {supported_types} format."), None

    return True,'Validated Succesfully--> moving on to the next step " File Extraction"',SUPPORTED_MIME_TYPES[mime_type]


def extract_pdf_with_pymupdf(file_data: bytes) -> str:
    try:
        pdf = fitz.open(stream=file_data, filetype="pdf")
        text = ""
        for page in pdf:         # allows page by page extraction
            page_text = page.get_text()
            if page_text:
                text += page_text + "\n"

        pdf.close()

        return text.strip()

    except Exception as e:
        log_warning(f"PyMuPDF extraction failed: {e}")
        raise TextExtractionError(f"PyMuPDF extraction failed: {e}")

def extract_pdf_with_pdfplumber(file_data: bytes) -> str:
    try:
        text = ""

        with pdfplumber.open(io.BytesIO(file_data)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()

                if page_text:
                    text += page_text + "\n"

        return text.strip()

    except Exception as e:
        log_error(f"pdfplumber extraction failed: {e}")
        raise TextExtractionError(f"pdfplumber extraction failed: {e}")


def extract_text_from_pdf(file_data: bytes) -> str:
    try:
        result, used_fallback = with_fallback(
            extract_pdf_with_pymupdf,
            extract_pdf_with_pdfplumber,
            file_data,
            log_fallback=True
        )

        if used_fallback:
            log_info(
                "PDF EXTRACTION succeeded using the pdfplumber fallback, "
                "context=extract_text_from_pdf"
            )

        return result

    except Exception as e:
        log_error(e, context="extract_text_from_pdf")
        raise FileParsingError(
            "Failed to extract text from PDF using both PyMuPDF and pdfplumber. "
            "The PDF may be corrupted, password-protected, or contain only scanned images. "
            "Please ensure it contains selectable text."
        ) from e


def extract_text_from_docx(file_data: bytes) -> str:
    try:
        doc = Document(io.BytesIO(file_data))

        text_parts = []

        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text_parts.append(paragraph.text.strip())

        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        text_parts.append(cell.text.strip())

        result = "\n".join(text_parts).strip()

        if not result:
            raise TextExtractionError(
                "No text could be extracted from the DOCX file."
            )

        log_info("DOCX text extraction succeeded")

        return result

    except Exception as e:
        log_error(e, context="extract_text_from_docx")

        raise FileParsingError(
            "Failed to extract text from DOCX. "
            "The document may be corrupted or contain no readable text."
        ) from e

def extract_text_from_doc(file_data: bytes) -> str:
    raise FileParsingError(
        "The .doc file format is not supported. "
        "Please convert your document to .docx or PDF and try again."
    )

def extract_text(file_data: bytes, file_type: str) -> str:
    if file_type == 'pdf':
        return extract_text_from_pdf(file_data)
    elif file_type == 'docx':
        return extract_text_from_docx(file_data)
    elif file_type == 'doc':
        return extract_text_from_doc(file_data)
    else:
        raise FileParsingError(
            f"Unsupported file type : {file_type} for text extraction...supported_types are : pdf,docx and doc"
        )
    
def parse_resume(file_data : bytes,file_name: str) -> Tuple[str,dict] :
    log_info(f"parsing_file : {file_name}",context= 'parse_resume_file')

    # Phases : -  1.Validate_file 
    #         2. Extract File 

    # Phase 01 : validate file

    try: 
        is_valid,msg,file_type = validate_file(file_data,file_name)
        if not is_valid :
            log_warning(f'validation failed for file {file_name}',context='parse_resume_file')
            raise FileValidationError(msg)

    except FileValidationError as e :
        raise 

    except Exception as e:
        log_error(e,context='parse_resume_file_validation')
        raise FileValidationError(
            'could not validate the uploaded file.Please ensure .it is valid PDF or DOCX'
        ) from e


    # Phase 02 : Extraction File

    try :
        text = extract_text(file_data,file_type)
        log_info(f'Text Extracted from file {file_name}',context='parse_resume_file_extraction')

    except FileParsingError:
        raise

    except Exception as e:
        log_error(e,context='parse_resume_file_extraction')
        raise FileParsingError(
            'An unexpected Error  occurred while processing the file.'
            'Please try again or contact support if the problem persists'
        ) from e

    metadata = {
        'filename' :  file_name,
        'file_type' : file_type,
        'file_size_bytes' : len(file_data),
        'text_length' : len(text),
        'success' : True,
    }

    return text,metadata