class StudioError(Exception):
    """Basisklasse; Meldungen sind fuer Benutzer lesbar (Deutsch)."""

class ComfyConnectionError(StudioError):
    """ComfyUI ist nicht erreichbar."""

class ComfyError(StudioError):
    """ComfyUI hat einen Workflow abgelehnt oder ist beim Ausfuehren fehlgeschlagen."""

class WorkflowError(StudioError):
    """Workflow/Manifest ungueltig oder passt nicht zur Anfrage."""
