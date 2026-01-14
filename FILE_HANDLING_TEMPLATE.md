# Full Stack File Handling Template (CSV & Excel Focus)

This guide provides a complete copy-pasteable template for implementing file uploads, listing, downloading, **and previewing** CSV and Excel files in a **FastAPI (Backend)** and **React (Frontend)** application.

---

## 1. Database Schema (SQLAlchemy)

Define a table to store file metadata. Do not store binary content in the database; store the file path instead.

```python
# models.py
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func
from .database import Base

class FileRecord(Base):
    __tablename__ = "files"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, index=True)          # Original filename (e.g., "data.csv")
    stored_filename = Column(String, unique=True)  # UUID or safe name on disk
    file_path = Column(String)                     # Relative path or full path
    content_type = Column(String)                  # MIME type
    file_size = Column(Integer)                    # Size in bytes
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())
```

---

## 2. Backend Implementation (FastAPI)

### Dependencies
Ensure you have `pandas` and `openpyxl` installed for parsing.
```bash
pip install pandas openpyxl
```

### Pydantic Models (Schemas)

```python
# schemas.py
from pydantic import BaseModel
from datetime import datetime
from typing import List, Dict, Any, Optional

class FileResponseModel(BaseModel):
    id: int
    filename: str
    content_type: str
    file_size: int
    uploaded_at: datetime

    class Config:
        from_attributes = True

# NEW: Schema for tabular preview data
class TablePreviewModel(BaseModel):
    columns: List[str]
    data: List[Dict[str, Any]]
    total_rows: int
    preview_rows: int
```

### API Routes

Includes `upload`, `list`, `download`, and the new `preview` endpoint.

```python
# routers/files.py
import os
import shutil
import uuid
import pandas as pd
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import models, schemas

router = APIRouter(prefix="/files", tags=["Files"])

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Allowed extensions for this template
ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}

def validate_file_extension(filename: str):
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Unsupported file extension. Allowed: {ALLOWED_EXTENSIONS}")

@router.post("/upload", response_model=schemas.FileResponseModel)
def upload_file(file: UploadFile = File(...), db: Session = Depends(get_db)):
    validate_file_extension(file.filename)
    
    # 1. Generate safe unique filename
    file_ext = os.path.splitext(file.filename)[1]
    stored_filename = f"{uuid.uuid4()}{file_ext}"
    file_path = os.path.join(UPLOAD_DIR, stored_filename)

    # 2. Save to disk
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # 3. Save metadata to DB
    db_file = models.FileRecord(
        filename=file.filename,
        stored_filename=stored_filename,
        file_path=file_path,
        content_type=file.content_type,
        file_size=os.path.getsize(file_path)
    )
    db.add(db_file)
    db.commit()
    db.refresh(db_file)
    
    return db_file

@router.get("/", response_model=List[schemas.FileResponseModel])
def list_files(db: Session = Depends(get_db)):
    return db.query(models.FileRecord).all()

@router.get("/download/{file_id}")
def download_file(file_id: int, db: Session = Depends(get_db)):
    db_file = db.query(models.FileRecord).filter(models.FileRecord.id == file_id).first()
    if not db_file or not os.path.exists(db_file.file_path):
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(
        path=db_file.file_path,
        filename=db_file.filename,
        media_type=db_file.content_type
    )

# NEW: Preview Endpoint for Tabular Data
@router.get("/preview/{file_id}", response_model=schemas.TablePreviewModel)
def preview_file(file_id: int, rows: int = 5, db: Session = Depends(get_db)):
    """
    Parses CSV/Excel and returns the first N rows as JSON.
    """
    db_file = db.query(models.FileRecord).filter(models.FileRecord.id == file_id).first()
    if not db_file or not os.path.exists(db_file.file_path):
        raise HTTPException(status_code=404, detail="File not found")

    file_path = db_file.file_path
    ext = os.path.splitext(db_file.filename)[1].lower()

    try:
        # Read only a subset of regular CSV/Excel to optimize performance
        if ext == '.csv':
            df = pd.read_csv(file_path, nrows=rows)
            # To get total rows accurately for CSV without reading whole file is hard, 
            # usually we just return what we have or do a separate count pass if needed.
            total_rows = 0 # Placeholder or implement line counting
        elif ext in ['.xlsx', '.xls']:
            # Excel doesn't support 'nrows' in the same efficient way as CSV for memory,
            # but pandas handles it reasonably well for previews.
            df = pd.read_excel(file_path, nrows=rows)
            total_rows = 0 
        else:
            raise HTTPException(400, "Preview not supported for this file type")
        
        # Replace NaN with None (JSON null)
        df = df.where(pd.notnull(df), None)

        return {
            "columns": list(df.columns),
            "data": df.to_dict(orient="records"),
            "total_rows": total_rows, # Optional: implement full count if needed
            "preview_rows": len(df)
        }

    except Exception as e:
        raise HTTPException(500, detail=f"Error parsing file: {str(e)}")
```

---

## 3. Frontend Implementation (React + Axios)

### API Service

Updates to `fileService.ts` to include the preview fetcher.

```typescript
// services/fileService.ts
import axios from 'axios';

const API_URL = 'http://localhost:8000/files';

export interface FileData {
  id: number;
  filename: string;
  content_type: string;
  file_size: number;
  uploaded_at: string;
}

export interface TablePreview {
  columns: string[];
  data: Record<string, any>[];
  preview_rows: number;
}

export const getFiles = async (): Promise<FileData[]> => {
  const response = await axios.get<FileData[]>(API_URL);
  return response.data;
};

export const uploadFile = async (file: File): Promise<FileData> => {
  const formData = new FormData();
  formData.append('file', file);
  
  const response = await axios.post<FileData>(`${API_URL}/upload`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return response.data;
};

export const getFilePreview = async (fileId: number): Promise<TablePreview> => {
  const response = await axios.get<TablePreview>(`${API_URL}/preview/${fileId}?rows=10`);
  return response.data;
};
```

### File Preview Component

A specialized component to render the table data.

```tsx
// components/FilePreview.tsx
import React, { useEffect, useState } from 'react';
import { getFilePreview, TablePreview } from '../services/fileService';

interface FilePreviewProps {
  fileId: number | null;
  onClose: () => void;
}

export const FilePreview: React.FC<FilePreviewProps> = ({ fileId, onClose }) => {
  const [data, setData] = useState<TablePreview | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (fileId) {
      loadPreview(fileId);
    }
  }, [fileId]);

  const loadPreview = async (id: number) => {
    setLoading(true);
    setError(null);
    try {
      const previewData = await getFilePreview(id);
      setData(previewData);
    } catch (err) {
      setError("Failed to load preview. Ensure the file is a valid CSV or Excel document.");
    } finally {
      setLoading(false);
    }
  };

  if (!fileId) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-lg shadow-xl w-full max-w-4xl max-h-[80vh] flex flex-col">
        
        {/* Header */}
        <div className="p-4 border-b flex justify-between items-center">
          <h3 className="text-lg font-bold">File Preview</h3>
          <button onClick={onClose} className="text-gray-500 hover:text-gray-700">✕</button>
        </div>

        {/* Content */}
        <div className="p-4 overflow-auto flex-1">
          {loading && <div className="text-center py-10">Loading preview...</div>}
          
          {error && (
            <div className="bg-red-50 text-red-600 p-4 rounded">
              {error}
            </div>
          )}

          {data && (
            <div className="overflow-x-auto">
              {/* Optional: Add badge for preview mode */}
              <div className="mb-2 text-sm text-gray-500 italic">
                Showing first {data.preview_rows} rows
              </div>

              <table className="min-w-full border text-sm">
                <thead className="bg-gray-100">
                  <tr>
                    {data.columns.map((col) => (
                      <th key={col} className="border px-4 py-2 font-medium text-gray-700 whitespace-nowrap">
                        {col}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.data.map((row, idx) => (
                    <tr key={idx} className="hover:bg-gray-50">
                      {data.columns.map((col) => (
                        <td key={`${idx}-${col}`} className="border px-4 py-2 whitespace-nowrap">
                          {row[col] !== null ? String(row[col]) : ''}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
```

---

## 4. Tuning for Production (Best Practices)

When handling Excel/CSV files in production, consider the following "Fine-tuning" adjustments:

1.  **DataFrame Optimization**:
    *   Pandas `read_excel` can be slow for large files. For massive Excel files, consider using `calamine` (via python-calamine) or just limiting the preview strictly.
    *   Always use `nrows` when possible to avoid loading 1GB+ files into RAM just for a preview.

2.  **Date & Type Parsing**:
    *   Pandas often infers dates poorly or as Objects.
    *   In `preview_file`, you may want to convert datetime objects to strings explicitly:
        ```python
        # Force string conversion for JSON serialization optimization
        df = df.applymap(lambda x: x.isoformat() if isinstance(x, datetime) else x)
        ```

3.  **Security**:
    *   **CSV Injection**: Be careful rendering CSV content directly in some older spreadsheet software, though safe for web JSON.
    *   **BOM Issues**: For CSVs, handling `utf-8-sig` vs `utf-8` is common. Pandas `encoding='utf-8-sig'` usually handles both well for reading.
