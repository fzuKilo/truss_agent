# CAD Plugin API Server

FastAPI backend server for AutoCAD .NET plugin integration.

## 📋 Overview

This server provides HTTP API endpoints that allow the AutoCAD .NET plugin to invoke the truss design workflow. It wraps the existing LangGraph workflow and exposes it as a REST API.

## 🏗️ Architecture

```
AutoCAD .NET Plugin
       ↓
   HTTP Request (POST /api/design/run)
       ↓
FastAPI Server (this module)
       ↓
LangGraph Workflow (existing code)
       ↓
Return Geometry Data (JSON)
       ↓
.NET Plugin draws to AutoCAD
```

## 📁 Directory Structure

```
cad_plugin_server/
├── __init__.py
├── main.py                    # FastAPI application and endpoints
├── api/
│   └── __init__.py
├── services/
│   ├── __init__.py
│   └── geometry_service.py    # Geometry data extraction
└── README.md                  # This file
```

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install fastapi uvicorn pydantic
```

Or install from requirements.txt:

```bash
pip install -r requirements.txt
```

### 2. Start the Server

**Option A: Using batch script (Windows)**
```cmd
start_api_server.bat
```

**Option B: Using Python directly**
```bash
python -m cad_plugin_server.main
```

**Option C: Using uvicorn**
```bash
uvicorn cad_plugin_server.main:app --host 127.0.0.1 --port 8000
```

### 3. Verify Server is Running

Open browser and navigate to:
- Root: http://127.0.0.1:8000
- Health check: http://127.0.0.1:8000/health
- API docs: http://127.0.0.1:8000/docs (auto-generated Swagger UI)

## 📡 API Endpoints

### GET /

Root endpoint - returns API information

**Response:**
```json
{
  "name": "Truss Design API",
  "version": "1.0.0",
  "status": "running",
  "endpoints": {
    "health": "/health",
    "design": "/api/design/run"
  }
}
```

### GET /health

Health check endpoint

**Response:**
```json
{
  "status": "healthy",
  "service": "Truss Design API",
  "version": "1.0.0",
  "components": {
    "api_server": "OK",
    "workflow": "OK"
  }
}
```

### POST /api/design/run

Main design endpoint - runs complete truss design workflow

**Request Body:**
```json
{
  "query": "Design a 24m x 12m grid truss with 4m height and 5kN/m^2 load",
  "mode": "nlu"
}
```

**Parameters:**
- `query` (string, required): Natural language design requirement or structured parameters
- `mode` (string, optional): Input mode
  - `"nlu"`: Natural language understanding (default)
  - `"manual"`: Structured parameters

**Response (Success):**
```json
{
  "status": "success",
  "message": "Design completed successfully",
  "truss_params": {
    "truss_type": "grid",
    "span": 24000,
    "span_y": 12000,
    "height": 4000,
    ...
  },
  "analysis_result": {
    "max_stress": 85.2,
    "max_displacement": 15.3,
    ...
  },
  "geometry": {
    "nodes": [
      {"id": 0, "x": 0.0, "y": 0.0, "z": 0.0},
      {"id": 1, "x": 3000.0, "y": 0.0, "z": 0.0},
      ...
    ],
    "members": [
      {"id": 0, "start_node": 0, "end_node": 1},
      {"id": 1, "start_node": 1, "end_node": 2},
      ...
    ],
    "bounds": {
      "min_x": 0.0,
      "max_x": 24000.0,
      "min_y": 0.0,
      "max_y": 12000.0,
      "min_z": 0.0,
      "max_z": 4000.0
    },
    "truss_type": "grid"
  },
  "summary": "Design Complete - GRID Truss\n\nGeometry:\n- Span: 24.0m x 12.0m\n..."
}
```

**Response (Error):**
```json
{
  "status": "error",
  "message": "Design workflow failed",
  "error": "Error message here"
}
```

## 🧪 Testing

### Automated Tests

Run the test suite:

```bash
python test_api_server.py
```

The test script will:
1. Check if server is running
2. Test root endpoint
3. Test health check endpoint
4. Optionally test design endpoints (time-consuming)

### Manual Testing with curl

**Test health check:**
```bash
curl http://127.0.0.1:8000/health
```

**Test design endpoint:**
```bash
curl -X POST http://127.0.0.1:8000/api/design/run \
  -H "Content-Type: application/json" \
  -d "{\"query\": \"Design a 12m span truss\", \"mode\": \"nlu\"}"
```

### Manual Testing with Postman

1. Import the API into Postman
2. Create a POST request to `http://127.0.0.1:8000/api/design/run`
3. Set Content-Type to `application/json`
4. Add request body:
   ```json
   {
     "query": "Design a 12m span simple truss with 2m height",
     "mode": "nlu"
   }
   ```
5. Send request and inspect response

## 🔧 Configuration

### Server Configuration

Edit `main.py` to change:
- **Host**: Default `127.0.0.1` (localhost only)
- **Port**: Default `8000`
- **CORS**: Currently allows all origins (for development)

### Timeout Settings

Default timeout: 5 minutes (300 seconds)

To change timeout in workflow execution, edit `main.py`:
```python
final_state = workflow.invoke(initial_state, {"recursion_limit": 50})
```

## 📊 Performance

**Expected Response Times:**
- Health check: < 100ms
- Simple 2D truss design: 1-3 minutes
- Complex 3D grid design: 2-5 minutes

**Factors affecting performance:**
- LLM API response time
- Ansys analysis complexity
- Optimization iterations (up to 8 rounds)

## 🐛 Troubleshooting

### Server won't start

**Error:** `ModuleNotFoundError: No module named 'fastapi'`

**Solution:** Install dependencies
```bash
pip install fastapi uvicorn pydantic
```

### API call times out

**Possible causes:**
1. Ansys not available
2. LLM API timeout
3. Complex design taking longer than expected

**Solutions:**
1. Check Ansys installation
2. Check LLM API configuration in `.env`
3. Increase timeout in client request

### Geometry data is empty

**Possible causes:**
1. Workflow failed but error not caught
2. Node/member data not generated

**Solutions:**
1. Check server logs for errors
2. Verify workflow completed successfully
3. Check `state` contains node/member data

## 📝 Development Notes

### Adding New Endpoints

1. Add endpoint function in `main.py`:
```python
@app.get("/api/new-endpoint")
async def new_endpoint():
    return {"message": "New endpoint"}
```

2. Update API documentation in this README

### Modifying Response Format

Edit the `DesignResponse` Pydantic model in `main.py`:
```python
class DesignResponse(BaseModel):
    # Add new fields here
    new_field: Optional[str] = None
```

### Extending Geometry Service

Edit `services/geometry_service.py` to:
- Add new geometry extraction methods
- Support additional truss types
- Include more metadata in response

## 🔒 Security Notes

**For Production Deployment:**

1. **Restrict CORS**: Change from `allow_origins=["*"]` to specific domains
2. **Add Authentication**: Implement API key or OAuth
3. **Use HTTPS**: Deploy behind reverse proxy with SSL
4. **Rate Limiting**: Add rate limiting middleware
5. **Input Validation**: Enhance request validation

## 📚 Related Documentation

- [Phase 8 Development Plan](../../Claude suggestion 4.0.txt)
- [Main Project README](../README.md)
- [Truss Agent Documentation](../docs/)

## 📄 Version History

### v1.0.0 (2025-11-19)
- Initial release
- Basic FastAPI server
- POST /api/design/run endpoint
- Geometry extraction service
- Health check endpoint

---

**Last Updated:** 2025-11-19
**Author:** Truss Agent Team
**Status:** Phase 8 Complete - Ready for Phase 9 (.NET Plugin Development)
