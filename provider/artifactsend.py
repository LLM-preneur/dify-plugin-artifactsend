from typing import Any

from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from artifactsend.api import ArtifactSend, ArtifactSendError


class ArtifactSendProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        try:
            ArtifactSend(credentials).call("GET", "/me")
        except ArtifactSendError as e:
            raise ToolProviderCredentialValidationError(str(e)) from None
