"""Service layer.

The :class:`app.services.ddr_service.DDRService` is the single entrypoint between
transport (API/CLI) and the processing pipeline. Supporting services (storage,
cache, logging) live alongside it.

Keep this package initializer import-light: low-level modules import
``app.services.logger`` during startup, so importing high-level services here can
create circular imports.
"""
