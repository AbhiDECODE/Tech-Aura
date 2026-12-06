from __future__ import annotations

from app.core.exceptions import NotFoundError
from app.modules.integrations.connectors.base import BaseConnector
from app.modules.integrations.connectors.google_workspace import (
    GmailConnector,
    GoogleCalendarConnector,
    GoogleDriveConnector,
)
from app.modules.integrations.connectors.providers import (
    GenericRestConnector,
    GoogleMapsConnector,
    Microsoft365Connector,
    RazorpayConnector,
    SlackConnector,
    WebhooksConnector,
    WhatsAppBusinessConnector,
)

CONNECTOR_INSTANCES: tuple[BaseConnector, ...] = (
    GmailConnector(),
    GoogleCalendarConnector(),
    GoogleDriveConnector(),
    WhatsAppBusinessConnector(),
    SlackConnector(),
    Microsoft365Connector(),
    RazorpayConnector(),
    GoogleMapsConnector(),
    GenericRestConnector(),
    WebhooksConnector(),
)

CONNECTOR_REGISTRY: dict[str, BaseConnector] = {
    connector.metadata.provider_key: connector for connector in CONNECTOR_INSTANCES
}


def get_connector(provider_key: str) -> BaseConnector:
    connector = CONNECTOR_REGISTRY.get(provider_key)
    if connector is None:
        raise NotFoundError(f"Integration provider '{provider_key}' is not registered.")
    return connector
