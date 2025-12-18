# Document Extraction Server - API Documentation

Complete API reference for integrating the document extraction server with your Expo mobile app.

---

## 🚀 Quick Start

### Base URL
```
http://your-server-ip:8000
```

### Authentication
All extraction endpoints require an API key in the header:
```
X-API-Key: your-api-key-here
```

---

## 📋 Endpoints

### Health Check
```http
GET /
```
No authentication required. Use to check if server is running.

**Response:**
```json
{"status": "ok", "message": "Document Extraction Server is running"}
```

---

### Extract Document (Markdown)
```http
POST /extract
```
Extracts document content and returns **markdown**.

**Headers:**
| Header | Value |
|--------|-------|
| `X-API-Key` | Your API key |

**Body:** `multipart/form-data`
| Field | Type | Description |
|-------|------|-------------|
| `file` | File | Document to extract |

**Response:**
```json
{
  "success": true,
  "file_name": "document",
  "completion_time_ms": 5432.5,
  "pages": [
    {
      "page": 1,
      "content": "# Title\n\nDocument content in markdown...",
      "content_length": 1234
    }
  ],
  "total_pages": 5,
  "input_tokens": 25000,
  "output_tokens": 500
}
```

---

### Extract Document (Structured JSON)
```http
POST /extract/structured
```
Extracts document content and returns **structured JSON** with typed elements.

**Response:**
```json
{
  "success": true,
  "file_name": "document",
  "completion_time_ms": 5432.5,
  "pages": [
    {
      "page": 1,
      "elements": [
        {"type": "heading", "level": 1, "text": "Title"},
        {"type": "paragraph", "text": "Some content..."},
        {"type": "table", "headers": ["Col1", "Col2"], "rows": [["A", "B"]]},
        {"type": "list", "style": "bullet", "items": ["Item 1", "Item 2"]}
      ],
      "raw_json": "..."
    }
  ],
  "total_pages": 1,
  "input_tokens": 25000,
  "output_tokens": 600
}
```

**Element Types:**
| Type | Fields |
|------|--------|
| `heading` | `level` (1-6), `text` |
| `paragraph` | `text` |
| `table` | `headers`, `rows` |
| `list` | `style` (bullet/numbered), `items` |
| `image` | `caption` |
| `quote` | `text` |
| `code` | `language`, `content` |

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

const API_URL = 'http://your-server-ip:8000';
const API_KEY = 'your-api-key-here';

// Types
interface Page {
  page: number;
  content: string;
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

interface StructuredElement {
  type: 'heading' | 'paragraph' | 'table' | 'list' | 'image' | 'quote' | 'code';
  [key: string]: any;
}

interface StructuredPage {
  page: number;
  elements: StructuredElement[];
  raw_json: string;
}

interface StructuredExtractionResult {
  success: boolean;
  file_name: string;
  completion_time_ms: number;
  pages: StructuredPage[];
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

// Extract document to markdown
export async function extractDocument(fileUri: string, fileName: string): Promise<ExtractionResult> {
  const response = await FileSystem.uploadAsync(
    `${API_URL}/extract`,
    fileUri,
    {
      httpMethod: 'POST',
      uploadType: FileSystem.FileSystemUploadType.MULTIPART,
      fieldName: 'file',
      parameters: {},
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

// Extract document to structured JSON
export async function extractDocumentStructured(fileUri: string, fileName: string): Promise<StructuredExtractionResult> {
  const response = await FileSystem.uploadAsync(
    `${API_URL}/extract/structured`,
    fileUri,
    {
      httpMethod: 'POST',
      uploadType: FileSystem.FileSystemUploadType.MULTIPART,
      fieldName: 'file',
      parameters: {},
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

### 3. Use in Component

```tsx
import React, { useState } from 'react';
import { View, Button, Text, ActivityIndicator, ScrollView } from 'react-native';
import { pickDocument, extractDocument } from '../services/documentExtractor';

export default function DocumentScreen() {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleExtract = async () => {
    try {
      setLoading(true);
      setError(null);
      
      // 1. Pick document
      const doc = await pickDocument();
      if (!doc) return;
      
      // 2. Extract content
      const extraction = await extractDocument(doc.uri, doc.name);
      
      // 3. Combine all pages
      const content = extraction.pages.map(p => p.content).join('\n\n---\n\n');
      setResult(content);
      
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={{ flex: 1, padding: 20 }}>
      <Button title="Select & Extract Document" onPress={handleExtract} />
      
      {loading && <ActivityIndicator size="large" style={{ marginTop: 20 }} />}
      
      {error && <Text style={{ color: 'red', marginTop: 20 }}>{error}</Text>}
      
      {result && (
        <ScrollView style={{ marginTop: 20 }}>
          <Text>{result}</Text>
        </ScrollView>
      )}
    </View>
  );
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

**Error Response Format:**
```json
{
  "detail": {
    "success": false,
    "error": "Error type",
    "detail": "Detailed message"
  }
}
```

---

## 📁 Supported File Types

| Category | Extensions |
|----------|------------|
| Documents | `.pdf`, `.doc`, `.docx`, `.odt`, `.rtf`, `.txt` |
| Presentations | `.ppt`, `.pptx`, `.odp` |
| Spreadsheets | `.xls`, `.xlsx`, `.ods`, `.csv` |
| Images | `.png`, `.jpg`, `.jpeg`, `.gif`, `.bmp`, `.webp` |

---

## ⚙️ Server Configuration

**Environment Variables (.env):**
```bash
# Required: OpenAI API key for vision model
OPENAI_API_KEY=sk-your-openai-key

# Optional: Vision model (default: gpt-4o-mini)
MODEL=gpt-4o-mini

# Optional: Pages processed concurrently (default: 10)
CONCURRENCY=30

# Optional: API keys for authentication (comma-separated)
API_KEYS=key1,key2,key3
```

---

## 🔧 Running the Server

```bash
cd doc-extraction-server
source venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 8000
```

**For production with ngrok:**
```bash
ngrok http 8000
```

Then use the ngrok URL in your Expo app.
