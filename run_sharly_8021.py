import uvicorn

import sharly_style_app


uvicorn.run(sharly_style_app.app, host="127.0.0.1", port=8021)
