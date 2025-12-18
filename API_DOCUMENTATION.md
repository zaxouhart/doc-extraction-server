# Document Extraction Server - API Documentation

API reference for integrating with your Expo mobile app.

---

## 🚀 Quick Start

### Base URL
```
https://doc-extraction-server.onrender.com
```

### Authentication
All endpoints require an API key header:
```
X-API-Key: your-api-key
```

---

## 📋 Main Endpoint

### POST /extract

Upload a document and receive **markdown content** per page.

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
      "content": "# Title\n\nDocument content in **markdown** format...",
      "content_length": 1234
    },
    {
      "page": 2,
      "content": "## Chapter 2\n\nMore content here...",
      "content_length": 567
    }
  ],
  "total_pages": 2,
  "input_tokens": 25000,
  "output_tokens": 500
}
```

**Key fields:**
- `pages[].content` - Markdown string for each page
- `pages[].page` - Page number (1-indexed)
- `total_pages` - Total number of pages

---

## 📱 Expo Integration

### 1. Install Dependencies

```bash
npx expo install expo-document-picker expo-file-system
```

### 2. Create API Service

Create `services/documentExtractor.ts`:

```typescript
import * as FileSystem from 'expo-file-system';
import * as DocumentPicker from 'expo-document-picker';

const API_URL = 'https://doc-extraction-server.onrender.com';
const API_KEY = 'your-api-key';

// Types
interface Page {
  page: number;
  content: string;  // Markdown string
  content_length: number;
}

interface ExtractionResult {
  success: boolean;
  file_name: string;
  completion_time_ms: number;
  pages: Page[];
  total_pages: number;
  input_tokens: number;
  output_tokens: number;
}

// Pick a document
export async function pickDocument() {
  const result = await DocumentPicker.getDocumentAsync({
    type: [
      'application/pdf',
      'application/msword',
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      'application/vnd.ms-powerpoint',
      'application/vnd.openxmlformats-officedocument.presentationml.presentation',
      'application/vnd.ms-excel',
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    ],
    copyToCacheDirectory: true,
  });

  if (result.canceled) {
    return null;
  }

  return result.assets[0];
}

// Extract document - returns markdown per page
export async function extractDocument(fileUri: string): Promise<ExtractionResult> {
  const response = await FileSystem.uploadAsync(
    `${API_URL}/extract`,
    fileUri,
    {
      httpMethod: 'POST',
      uploadType: FileSystem.FileSystemUploadType.MULTIPART,
      fieldName: 'file',
      headers: {
        'X-API-Key': API_KEY,
      },
    }
  );

  if (response.status !== 200) {
    const error = JSON.parse(response.body);
    throw new Error(error.detail?.error || 'Extraction failed');
  }

  return JSON.parse(response.body);
}
```

### 3. Usage Example

```typescript
import { pickDocument, extractDocument } from './services/documentExtractor';

async function handleExtract() {
  // 1. Pick document
  const doc = await pickDocument();
  if (!doc) return;

  // 2. Extract content
  const result = await extractDocument(doc.uri);

  // 3. Access markdown pages
  result.pages.forEach(page => {
    console.log(`Page ${page.page}:`);
    console.log(page.content);  // This is markdown
  });

  // Or combine all pages
  const allContent = result.pages.map(p => p.content).join('\n\n---\n\n');
}
```

### 4. Display Markdown

Use `react-native-markdown-display` to render the markdown:

```bash
npm install react-native-markdown-display
```

```tsx
import Markdown from 'react-native-markdown-display';

function DocumentViewer({ content }: { content: string }) {
  return <Markdown>{content}</Markdown>;
}
```

---

## ⚠️ Error Responses

| Status | Error | Description |
|--------|-------|-------------|
| 400 | Unsupported file type | File extension not supported |
| 401 | Missing API key | X-API-Key header not provided |
| 403 | Invalid API key | API key not valid |
| 500 | Extraction failed | Processing error |

---

## 📁 Supported File Types

| Category | Extensions |
|----------|------------|
| Documents | `.pdf`, `.doc`, `.docx`, `.odt`, `.rtf`, `.txt` |
| Presentations | `.ppt`, `.pptx`, `.odp` |
| Spreadsheets | `.xls`, `.xlsx`, `.ods`, `.csv` |
| Images | `.png`, `.jpg`, `.jpeg`, `.gif`, `.bmp`, `.webp` |

---

## 🔧 Other Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /` | Health check (no auth required) |
| `POST /extract/structured` | Returns structured JSON instead of markdown (optional) |
