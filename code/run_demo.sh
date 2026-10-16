#!/bin/bash
# Starts the whole prototype: MQTT broker, server, sensor simulator, dashboard and the in-vehicle unit.
# The dashboard keeps running after the camera window is closed; stop everything with Ctrl+C.
cd "$(dirname "$0")"
PY=.venv/bin/python
mkdir -p logs

if ! pgrep -x mosquitto > /dev/null; then
    /opt/homebrew/opt/mosquitto/sbin/mosquitto -p 1883 -d
    echo "MQTT broker started"
fi

$PY server.py > logs/server.log 2>&1 &
SERVER=$!
$PY sensor_simulator.py > logs/simulator.log 2>&1 &
SIM=$!
$PY web_server.py > logs/web.log 2>&1 &
DASH=$!
trap 'kill $SERVER $SIM $DASH 2>/dev/null; exit 0' EXIT INT TERM

# Wait until the dashboard answers before opening the browser
for _ in $(seq 1 30); do
    curl -s -o /dev/null http://localhost:8080/api/health && break
    sleep 1
done
echo "Dashboard: http://localhost:8080"
[ -z "$DMS_NO_BROWSER" ] && open http://localhost:8080 2>/dev/null

$PY vehicle_unit.py "$@"
echo
echo "Camera unit stopped. Dashboard is still running at http://localhost:8080 - press Ctrl+C to stop everything."
wait $DASH
