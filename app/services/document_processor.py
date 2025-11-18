import os
import mimetypes
from typing import Optional
import PyPDF2
import docx
import pandas as pd
from io import StringIO
import aiofiles
from fastapi import UploadFile, HTTPException

class DocumentProcessor:
    """Handles document text extraction for various file formats"""
    
    SUPPORTED_TYPES = {
        'application/pdf': 'pdf',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'docx',
        'text/plain': 'txt',
        'text/csv': 'csv',
        'application/vnd.ms-excel': 'csv',
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': 'xlsx'
    }
    
    @classmethod
    async def extract_text(cls, file_path: str, file_type: str) -> str:
        """Extract text content from uploaded file"""
        try:
            if file_type == 'pdf':
                return await cls._extract_pdf_text(file_path)
            elif file_type == 'docx':
                return await cls._extract_docx_text(file_path)
            elif file_type == 'txt':
                return await cls._extract_txt_text(file_path)
            elif file_type in ['csv', 'xlsx']:
                return await cls._extract_csv_text(file_path, file_type)
            else:
                raise HTTPException(status_code=400, detail=f"Unsupported file type: {file_type}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error extracting text: {str(e)}")
    
    @classmethod
    async def _extract_pdf_text(cls, file_path: str) -> str:
        """Extract text from PDF file"""
        text = ""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    text += page.extract_text() + "\n"
        except Exception as e:
            raise Exception(f"Error reading PDF: {str(e)}")
        return text.strip()
    
    @classmethod
    async def _extract_docx_text(cls, file_path: str) -> str:
        """Extract text from DOCX file"""
        try:
            doc = docx.Document(file_path)
            text = ""
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            return text.strip()
        except Exception as e:
            raise Exception(f"Error reading DOCX: {str(e)}")
    
    @classmethod
    async def _extract_txt_text(cls, file_path: str) -> str:
        """Extract text from TXT file"""
        try:
            async with aiofiles.open(file_path, mode='r', encoding='utf-8') as file:
                return await file.read()
        except UnicodeDecodeError:
            # Try with different encoding
            async with aiofiles.open(file_path, mode='r', encoding='latin-1') as file:
                return await file.read()
        except Exception as e:
            raise Exception(f"Error reading TXT: {str(e)}")
    
    @classmethod
    async def _extract_csv_text(cls, file_path: str, file_type: str) -> str:
        """Extract text from CSV/Excel file"""
        try:
            if file_type == 'csv':
                df = pd.read_csv(file_path)
            else:  # xlsx
                df = pd.read_excel(file_path)
            
            # Convert DataFrame to readable text format
            text = f"Dataset with {len(df)} rows and {len(df.columns)} columns.\n\n"
            text += f"Columns: {', '.join(df.columns.tolist())}\n\n"
            
            # Add sample data (first few rows)
            text += "Sample data:\n"
            text += df.head(10).to_string(index=False)
            
            # Add summary statistics for numerical columns
            numeric_cols = df.select_dtypes(include=['number']).columns
            if not numeric_cols.empty:
                text += "\n\nNumerical summary:\n"
                text += df[numeric_cols].describe().to_string()
            
            return text
        except Exception as e:
            raise Exception(f"Error reading {file_type.upper()}: {str(e)}")
    
    @classmethod
    def get_file_type(cls, filename: str, content_type: str) -> str:
        """Determine file type from filename and content type"""
        # First try content type
        if content_type in cls.SUPPORTED_TYPES:
            return cls.SUPPORTED_TYPES[content_type]
        
        # Fallback to file extension
        _, ext = os.path.splitext(filename.lower())
        ext_mapping = {
            '.pdf': 'pdf',
            '.docx': 'docx',
            '.txt': 'txt',
            '.csv': 'csv',
            '.xlsx': 'xlsx'
        }
        
        if ext in ext_mapping:
            return ext_mapping[ext]
        
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {filename}")
    
    @classmethod
    def validate_file(cls, file: UploadFile, max_size: int) -> bool:
        """Validate uploaded file"""
        # Check file size (this is approximate, actual size check happens during upload)
        if hasattr(file, 'size') and file.size and file.size > max_size:
            raise HTTPException(status_code=413, detail=f"File too large. Maximum size: {max_size} bytes")
        
        # Check file type
        file_type = cls.get_file_type(file.filename, file.content_type)
        
        return True