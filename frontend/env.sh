#!/bin/sh

# Replace environment variables in JavaScript files at runtime
# This allows dynamic configuration without rebuilding the image

# Create runtime config file
cat <<EOF > /usr/share/nginx/html/config.js
window.__RUNTIME_CONFIG__ = {
  VITE_API_BASE_URL: "${VITE_API_BASE_URL:-http://localhost:8001}",
  VITE_APP_NAME: "${VITE_APP_NAME:-Grid AutoPilot}",
  VITE_WS_URL: "${VITE_WS_URL:-ws://localhost:8001/ws}"
};
EOF

echo "Runtime configuration created successfully"
