# Document Extraction Server - API Documentation

Extract text from documents (PDF, DOCX, PPTX, XLSX, etc.) via OCR.

---

## 🚀 Quick Start

### Base URL
```
https://doc-extraction-server.onrender.com
```

### Authentication
```
X-API-Key: your-api-key
```

---

## 📋 Main Endpoint

### POST /extract

Upload a document → Get **clean plain text** per page.

**Request:**
```bash
curl -X POST "https://doc-extraction-server.onrender.com/extract" \
  -H "X-API-Key: your-api-key" \
  -F "file=@document.pdf"
```

**Response:**
```json
{
  "success": true,
  "file_name": "document",
  "completion_time_ms": 5432.5,
  "pages": [
    {
      "page": 1,
      "content": "Samuel & Nathanel,\n\nIt was great to see you on Friday, thank you for coming over. We are really excited at the prospect of working with you.\n\n1. Transaction Structure\n   Acquirer: EnterpriseJungle Inc\n   New Company: AlumnAI",
      "content_length": 234
    }
  ],
  "total_pages": 1
}
```

**Output Format:**
- ✅ Clean plain text
- ✅ Natural paragraphs
- ✅ No markdown symbols (#, **, |, >, etc.)
- ✅ Tables formatted as readable text

---

## 📱 Expo Integration

### Install
```bash
npx expo install expo-document-picker expo-file-system
```

### Service (`services/documentExtractor.ts`)

```typescript
import * as FileSystem from 'expo-file-system';
import * as DocumentPicker from 'expo-document-picker';

const API_URL = 'https://doc-extraction-server.onrender.com';
const API_KEY = 'your-api-key';

interface Page {
  page: number;
  content: string;  // Plain text
  content_length: number;
}

interface ExtractionResult {
  success: boolean;
  file_name: string;
  completion_time_ms: number;
  pages: Page[];
  total_pages: number;
}

export async function pickDocument() {
  const result = await DocumentPicker.getDocumentAsync({
    type: [
      'application/pdf',
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      'application/vnd.openxmlformats-officedocument.presentationml.presentation',
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    ],
    copyToCacheDirectory: true,
  });

  return result.canceled ? null : result.assets[0];
}

export async function extractDocument(fileUri: string): Promise<ExtractionResult> {
  const response = await FileSystem.uploadAsync(
    `${API_URL}/extract`,
    fileUri,
    {
      httpMethod: 'POST',
      uploadType: FileSystem.FileSystemUploadType.MULTIPART,
      fieldName: 'file',
      headers: { 'X-API-Key': API_KEY },
    }
  );

  if (response.status !== 200) {
    const error = JSON.parse(response.body);
    throw new Error(error.detail?.error || 'Extraction failed');
  }

  return JSON.parse(response.body);
}
```

### Usage

```typescript
const doc = await pickDocument();
if (!doc) return;

const result = await extractDocument(doc.uri);

// Each page has plain text content
result.pages.forEach(page => {
  console.log(`Page ${page.page}: ${page.content}`);
});
```

---

## ⚠️ Errors

| Status | Error |
|--------|-------|
| 400 | Unsupported file type |
| 401 | Missing API key |
| 403 | Invalid API key |
| 500 | Extraction failed |

---

## 📁 Supported Files

`.pdf`, `.doc`, `.docx`, `.ppt`, `.pptx`, `.xls`, `.xlsx`, `.odt`, `.rtf`, `.txt`, `.png`, `.jpg`

---

## 🔧 Other Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /` | Health check |
| `POST /extract/structured` | Returns JSON with typed elements |
