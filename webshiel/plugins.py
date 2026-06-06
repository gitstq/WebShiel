"""
Plugin System for WebShiel.
Provides middleware and hook infrastructure for extending functionality.
"""

import os
import importlib
import logging
from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)


class HookPoint(Enum):
    """Available hook points in the pipeline."""
    BEFORE_FETCH = "before_fetch"
    AFTER_FETCH = "after_fetch"
    BEFORE_PARSE = "before_parse"
    AFTER_PARSE = "after_parse"
    BEFORE_EXTRACT = "before_extract"
    AFTER_EXTRACT = "after_extract"
    BEFORE_SAVE = "before_save"
    AFTER_SAVE = "after_save"
    ON_ERROR = "on_error"
    ON_PAGE_COMPLETE = "on_page_complete"


@dataclass
class PluginContext:
    """Context passed through the plugin pipeline."""
    url: str = ""
    response: Any = None
    html: str = ""
    parsed_tree: Any = None
    extracted_data: Any = None
    storage_path: str = ""
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class Middleware:
    """Base middleware class."""

    name: str = "base_middleware"

    def before_fetch(self, context: PluginContext) -> PluginContext:
        return context

    def after_fetch(self, context: PluginContext) -> PluginContext:
        return context

    def before_parse(self, context: PluginContext) -> PluginContext:
        return context

    def after_parse(self, context: PluginContext) -> PluginContext:
        return context

    def before_extract(self, context: PluginContext) -> PluginContext:
        return context

    def after_extract(self, context: PluginContext) -> PluginContext:
        return context

    def before_save(self, context: PluginContext) -> PluginContext:
        return context

    def after_save(self, context: PluginContext) -> PluginContext:
        return context

    def on_error(self, context: PluginContext) -> PluginContext:
        return context


class PluginManager:
    """Manages plugins and middleware pipeline."""

    def __init__(self):
        self._middlewares: List[Middleware] = []
        self._hooks: Dict[HookPoint, List[Callable]] = {h: [] for h in HookPoint}

    def add_middleware(self, middleware: Middleware) -> "PluginManager":
        """Add a middleware to the pipeline."""
        self._middlewares.append(middleware)
        logger.info(f"Added middleware: {middleware.name}")
        return self

    def register_hook(self, hook_point: HookPoint, callback: Callable) -> "PluginManager":
        """Register a callback for a hook point."""
        self._hooks[hook_point].append(callback)
        return self

    def execute_hook(self, hook_point: HookPoint, context: PluginContext) -> PluginContext:
        """Execute all callbacks for a hook point."""
        for callback in self._hooks[hook_point]:
            try:
                context = callback(context)
            except Exception as e:
                logger.error(f"Hook error ({hook_point.value}): {e}")
        return context

    def process(self, hook_point: HookPoint, context: PluginContext) -> PluginContext:
        """Process context through middleware for given hook point."""
        # Execute middleware
        method_name = hook_point.value
        for middleware in self._middlewares:
            try:
                method = getattr(middleware, method_name, None)
                if method:
                    context = method(context)
            except Exception as e:
                logger.error(f"Middleware error ({middleware.name}.{method_name}): {e}")

        # Execute hooks
        context = self.execute_hook(hook_point, context)

        return context

    def load_plugins_from_dir(self, plugins_dir: str) -> int:
        """Load plugins from a directory.

        Args:
            plugins_dir: Path to plugins directory.

        Returns:
            Number of plugins loaded.
        """
        if not os.path.isdir(plugins_dir):
            logger.warning(f"Plugins directory not found: {plugins_dir}")
            return 0

        loaded = 0
        for filename in os.listdir(plugins_dir):
            if filename.endswith(".py") and not filename.startswith("_"):
                filepath = os.path.join(plugins_dir, filename)
                try:
                    spec = importlib.util.spec_from_file_location(filename[:-3], filepath)
                    if spec and spec.loader:
                        module = importlib.util.module_from_spec(spec)
                        spec.loader.exec_module(module)

                        # Find Middleware subclasses
                        for attr_name in dir(module):
                            attr = getattr(module, attr_name)
                            if (isinstance(attr, type) and
                                    issubclass(attr, Middleware) and
                                    attr != Middleware):
                                self.add_middleware(attr())
                                loaded += 1
                except Exception as e:
                    logger.error(f"Failed to load plugin {filename}: {e}")

        logger.info(f"Loaded {loaded} plugins from {plugins_dir}")
        return loaded

    @property
    def middleware_count(self) -> int:
        return len(self._middlewares)

    def list_middlewares(self) -> List[str]:
        return [m.name for m in self._middlewares]
