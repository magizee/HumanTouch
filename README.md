# HumanTouch

Business-class prototype of a Fiverr design-finishing workflow.

## Hosted demo

Production hosting uses a static Vercel Hobby deployment. There are no hosted functions, paid databases, AI API keys, or paid model endpoints.

- Uploads, assignments, review decisions, and images live in the visitor’s IndexedDB. A different device or browser starts a separate demo.
- Production checks run using browser canvas and Tesseract.js OCR. The original Logo/Emblem demo scores remain 83% AI likelihood and 42 overall.
- Final-work AI checks run `Organika/sdxl-detector` locally through Transformers.js/ONNX. The first run downloads approximately 354 MB from Hugging Face; later runs can reuse browser cache. Model and OCR downloads need internet access.
- If the detector cannot run, the submission requires employee review. No AI prediction or automatic approval is fabricated.
- AI likelihood above 20% requires employee review. Employees may approve with production warnings; warnings and the employee override stay on record. Automatic delivery still requires production checks to pass.
- Reset clears that browser’s demo work. It does not affect another visitor’s demo.

Vercel Hobby is free within its included limits; reaching limits can pause the site. Do not upgrade the project or enable paid add-ons for this class demo. Deployment protection remains as configured in Vercel.

### Deploy

Link `frontend/` to the existing `humantouch-demo` project with the Vercel CLI. Then run `npm run deploy:static` from `frontend/`. The script builds and uploads only static output from an isolated directory, excluding the Python backend, uploaded user files, and credentials.

### Local development

Run the Python API with `cd backend && .venv/bin/uvicorn app.main:app --reload --port 8000` and the frontend with `cd frontend && npm run dev`.

For the browser-only mode, use `VITE_BROWSER_DEMO=true npm run dev`, or build and run `npm run preview`. Setting `VITE_API_BASE` explicitly connects to that API instead of browser storage.
