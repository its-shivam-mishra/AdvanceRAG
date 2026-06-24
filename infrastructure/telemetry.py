import logging
from fastapi import FastAPI

logger = logging.getLogger("infrastructure.telemetry")

def setup_telemetry(app: FastAPI):
    """Configures OpenTelemetry instrumentation for the FastAPI application."""
    try:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
        from opentelemetry import trace
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import SimpleSpanProcessor, ConsoleSpanExporter

        # Set up basic tracer provider
        provider = TracerProvider()
        processor = SimpleSpanProcessor(ConsoleSpanExporter())
        provider.add_span_processor(processor)
        trace.set_tracer_provider(provider)

        # Instrument FastAPI
        FastAPIInstrumentor.instrument_app(app)
        logger.info("OpenTelemetry instrumentation enabled.")
    except ImportError:
        logger.warning("OpenTelemetry packages not found. Skipping instrumentation.")
