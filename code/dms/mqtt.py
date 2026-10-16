"""Thin wrapper around paho-mqtt with JSON payloads."""
import json
import logging

import paho.mqtt.client as mqtt

from . import config

log = logging.getLogger(__name__)


class MqttBus:
    def __init__(self, client_id: str, will_topic: str | None = None):
        self._handlers: dict[str, callable] = {}
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)
        if will_topic:
            # Last Will and Testament: broker publishes "offline" if we disappear (Section 2.6).
            self.client.will_set(will_topic, "offline", qos=1, retain=True)
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message

    def connect(self, host: str = config.MQTT_HOST, port: int = config.MQTT_PORT):
        self.client.connect(host, port, keepalive=30)
        self.client.loop_start()

    def close(self):
        self.client.loop_stop()
        self.client.disconnect()

    def subscribe(self, topic_filter: str, handler, qos: int = 1):
        """handler(topic: str, payload: dict)"""
        self._handlers[topic_filter] = (handler, qos)
        if self.client.is_connected():
            self.client.subscribe(topic_filter, qos)

    def publish(self, topic: str, payload, qos: int = 0, retain: bool = False):
        data = payload if isinstance(payload, str) else json.dumps(payload)
        self.client.publish(topic, data, qos=qos, retain=retain)

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        log.info("MQTT connected: %s", reason_code)
        for topic_filter, (_, qos) in self._handlers.items():
            client.subscribe(topic_filter, qos)

    def _on_message(self, client, userdata, msg):
        try:
            payload = json.loads(msg.payload.decode())
        except (UnicodeDecodeError, json.JSONDecodeError):
            payload = msg.payload.decode(errors="replace")
        for topic_filter, (handler, _) in self._handlers.items():
            if mqtt.topic_matches_sub(topic_filter, msg.topic):
                try:
                    handler(msg.topic, payload)
                except Exception:
                    log.exception("Handler failed for %s", msg.topic)
