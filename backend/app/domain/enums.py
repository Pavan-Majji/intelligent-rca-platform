"""Enumerations shared by the API, database, fault scripts and runner.

Values are stable strings because they are stored in the database,
written to ``meta.json`` and sent to the frontend.
"""

from enum import StrEnum


class FaultType(StrEnum):
    """The six fault types injected into the target system."""

    SERVICE_CRASH = "service_crash"
    DB_CACHE_FAILURE = "db_cache_failure"
    NETWORK_DELAY = "network_delay"
    API_TIMEOUT = "api_timeout"
    CONFIG_ERROR = "config_error"
    BAD_DEPLOYMENT = "bad_deployment"


class ExperimentStatus(StrEnum):
    """Life cycle of one experiment run."""

    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ServiceKind(StrEnum):
    """Role of a service in the target system."""

    GATEWAY = "gateway"
    APPLICATION = "application"
    DATASTORE = "datastore"
    MESSAGING = "messaging"
