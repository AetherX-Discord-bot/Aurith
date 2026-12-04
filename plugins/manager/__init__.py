import os
import importlib
import sys
import inspect
import json
import asyncio

class PluginManager:
    def __init__(self, plugins_dir="plugins"):
        self.plugins_dir = plugins_dir # Moves the plugins directory from function to the class
        self.loaded_plugins = []
        self.started_plugins = []
        self.enabled_plugins_file = os.path.join(os.getcwd(), "enabled_plugins.json")
        self.enabled_plugins = self._load_enabled_plugins()

    def _load_enabled_plugins(self):
        """Load enabled plugins configuration"""
        if os.path.exists(self.enabled_plugins_file):
            try:
                with open(self.enabled_plugins_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Error loading enabled plugins config: {e}")
                return {}
        return {}

    def _save_enabled_plugins(self):
        """Save enabled plugins configuration"""
        try:
            with open(self.enabled_plugins_file, 'w') as f:
                json.dump(self.enabled_plugins, f, indent=2)
        except Exception as e:
            print(f"Error saving enabled plugins config: {e}")

    def is_plugin_enabled(self, plugin_name):
        """Check if a plugin is enabled"""
        return self.enabled_plugins.get(plugin_name, True)  # Default to enabled

    def enable_plugin(self, plugin_name):
        """Enable a plugin"""
        self.enabled_plugins[plugin_name] = True
        self._save_enabled_plugins()

    def disable_plugin(self, plugin_name):
        """Disable a plugin"""
        self.enabled_plugins[plugin_name] = False
        self._save_enabled_plugins()

    def discover_plugins(self):
        """Discover plugin directories containing an __init__.py."""
    
        if not os.path.exists(self.plugins_dir):
            return []
    
        plugin_dirs = []
    
        for item in os.listdir(self.plugins_dir):
            path = os.path.join(self.plugins_dir, item)
    
            if (
                not os.path.isdir(path)
                or item.startswith("__")
                or item == "manager"
            ):
                continue
            
            init_file = os.path.join(path, "__init__.py")
    
            if not os.path.isfile(init_file):
                continue
            
            plugin_dirs.append(item)
    
        return plugin_dirs

    def load_plugin(self, plugin_name):
        """Load a single plugin module"""
        try:
            module_name = f"{self.plugins_dir}.{plugin_name}"
            if module_name in sys.modules:
                module = sys.modules[module_name]
                if module not in self.loaded_plugins:
                    self.loaded_plugins.append(module)
                return module

            module = importlib.import_module(module_name)
            self.loaded_plugins.append(module)
            return module
        except ImportError as e:
            print(f"Failed to load plugin {plugin_name}: {e}")
            return None
        except Exception as e:
            print(f"Error loading plugin {plugin_name}: {e}")
            return None

    def get_available_plugins(self):
        """Return plugin directory names"""
        return self.discover_plugins()

    def get_plugin_module(self, plugin_name):
        """Return a loaded plugin module by directory name"""
        module_name = f"{self.plugins_dir}.{plugin_name}"
        for plugin in self.loaded_plugins:
            if getattr(plugin, '__name__', '') == module_name:
                return plugin
        return None

    def unload_plugin(self, plugin_name):
        """Unload a loaded plugin module"""
        module_name = f"{self.plugins_dir}.{plugin_name}"
        plugin = self.get_plugin_module(plugin_name)
        if not plugin:
            return False

        if hasattr(plugin, 'on_shutdown') and callable(plugin.on_shutdown):
            try:
                plugin.on_shutdown()
            except Exception as e:
                print(f"Error shutting down plugin {plugin.__name__}: {e}")

        try:
            self.loaded_plugins.remove(plugin)
        except ValueError:
            pass

        if module_name in sys.modules:
            del sys.modules[module_name]

        return True

    def start_plugin(self, plugin_name):
        """Load and start a plugin if enabled"""
        module = self.load_plugin(plugin_name)
        if not module:
            return False

        if hasattr(module, 'start') and callable(module.start):
            try:
                result = module.start()
                if result:
                    if isinstance(result, list):
                        self.started_plugins.extend(result)
                    else:
                        self.started_plugins.append(result)
                print(f"Started plugin: {module.__name__}")
            except Exception as e:
                print(f"Error starting plugin {module.__name__}: {e}")
                return False
        return True

    def load_all_plugins(self):
        """Load all discovered plugins that are enabled"""
        plugin_dirs = self.discover_plugins()
        for plugin_name in plugin_dirs:
            if self.is_plugin_enabled(plugin_name):
                self.load_plugin(plugin_name)

    def start_plugins(self):
        """Start all loaded plugins that have a start() function"""
        for plugin in self.loaded_plugins:
            if hasattr(plugin, 'start') and callable(plugin.start):
                try:
                    result = plugin.start()
                    if result:  # If start returns threads or objects
                        if isinstance(result, list):
                            self.started_plugins.extend(result)
                        else:
                            self.started_plugins.append(result)
                    print(f"Started plugin: {plugin.__name__}")
                except Exception as e:
                    print(f"Error starting plugin {plugin.__name__}: {e}")

    def handle_message(self, content, ctx):
        """Call handle_message on all plugins that have it"""
        for plugin in self.loaded_plugins:
            if hasattr(plugin, 'handle_message') and callable(plugin.handle_message):
                try:
                    plugin.handle_message(content, ctx)
                except Exception as e:
                    print(f"Error in plugin {plugin.__name__} handle_message: {e}")

    def shutdown_plugins(self):
        """Shutdown all plugins that have on_shutdown"""
        for plugin in self.loaded_plugins:
            if hasattr(plugin, 'on_shutdown') and callable(plugin.on_shutdown):
                try:
                    plugin.on_shutdown()
                except Exception as e:
                    print(f"Error shutting down plugin {plugin.__name__}: {e}")

        # Also shutdown started plugins if they have join
        for started in self.started_plugins:
            if hasattr(started, 'join'):
                try:
                    started.join()
                except Exception as e:
                    print(f"Error joining started plugin: {e}")

# Global plugin manager instance
plugin_manager = PluginManager()

def load_plugins():
    """Convenience function to load all plugins"""
    plugin_manager.load_all_plugins()
    plugin_manager.start_plugins()
    return plugin_manager

def get_plugin_manager():
    """Get the global plugin manager"""
    return plugin_manager