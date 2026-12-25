import json
import os


class JsonStorage:
    """Настройки и статистика в файлах. Для сервера заменить этот класс."""

    def __init__(self, root="data"):
        self.root = root
        os.makedirs(root, exist_ok=True)

    def load(self, name, default):
        path = os.path.join(self.root, name + ".json")
        if not os.path.exists(path):
            self.save(name, default)
            return default
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return {**default, **data} if isinstance(default, dict) else data

    def save(self, name, data):
        with open(os.path.join(self.root, name + ".json"), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
