import os

# Dify hands files over by address. The SDK waits 5 seconds for one by default, which is short for a large deck.
os.environ.setdefault("HTTPX_TIMEOUT", "30")

from dify_plugin import DifyPluginEnv, Plugin

plugin = Plugin(DifyPluginEnv(MAX_REQUEST_TIMEOUT=300))

if __name__ == "__main__":
    plugin.run()
