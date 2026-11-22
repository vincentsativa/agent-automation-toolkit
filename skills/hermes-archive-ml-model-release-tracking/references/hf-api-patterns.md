# Hugging Face API Query Patterns

## Base URL
```
https://huggingface.co/api/models
```

## Common Queries

### Official org recent uploads
```bash
curl -s "https://huggingface.co/api/models?author=ORG_NAME&sort=lastModified&direction=-1&limit=20"
```

### Keyword search (community + official)
```bash
curl -s "https://huggingface.co/api/models?search=KEYWORD&sort=lastModified&direction=-1&limit=20"
```

### Filter by tag (e.g., llama, qwen, nemotron)
```bash
curl -s "https://huggingface.co/api/models?filter=TAG&sort=lastModified&direction=-1&limit=20"
```

### Parse with Python
```python
import sys, json
data = json.load(sys.stdin)
for m in data:
    print(f'{m["modelId"]} - {m.get("lastModified", "unknown")}')
```

## Useful Filters
| Filter | Meaning |
|--------|---------|
| `author=deepseek-ai` | Official DeepSeek org |
| `author=nvidia` | Official NVIDIA org |
| `author=Qwen` | Official Qwen org |
| `author=Z.ai` | Official Z.ai/GLM org |
| `filter=llama` | Llama-tagged models |
| `filter=qwen` | Qwen-tagged models |
| `filter=nemotron` | Nemotron-tagged models |
| `filter=glm` | GLM-tagged models |

## Response Fields
- `modelId`, full repo ID (e.g., `deepseek-ai/DeepSeek-V4-Pro`)
- `lastModified`, ISO timestamp
- `tags`, list of tags
- `author`, org/user
- `private`, boolean
- `gated`, boolean