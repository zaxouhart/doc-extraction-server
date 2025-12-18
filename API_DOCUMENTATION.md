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

Upload a document → Get **markdown content** per page.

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
      "content": "# Title\n\nDocument content in markdown format...\n\n## Section\n\nMore content here.",
      "content_length": 234
    }
  ],
  "total_pages": 1,
  "input_tokens": 25000,
  "output_tokens": 500
}
```

**Output Format:**
- Markdown formatted text
- Use a markdown renderer to display in your app

---

## 📱 Expo Integration

### Install
```bash
npx expo install expo-document-picker expo-file-system react-native-markdown-display
```

### Service (`services/documentExtractor.ts`)

```typescript
import * as FileSystem from 'expo-file-system';
import * as DocumentPicker from 'expo-document-picker';

const API_URL = 'https://doc-extraction-server.onrender.com';
const API_KEY = 'your-api-key';

interface Page {
  page: number;
  content: string;  // Markdown content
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

### Display with Markdown Renderer

```tsx
import Markdown from 'react-native-markdown-display';

function DocumentViewer({ pages }) {
  return (
    <ScrollView>
      {pages.map(page => (
        <View key={page.page}>
          <Text>Page {page.page}</Text>
          <Markdown>{page.content}</Markdown>
        </View>
      ))}
    </ScrollView>
  );
}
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
