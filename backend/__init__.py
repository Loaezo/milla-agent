import toml

with open("pyproject.toml", "r") as f:
    pyproject_data = toml.load(f)

APP_NAME = pyproject_data["project"]["name"]
APP_VERSION = pyproject_data["project"]["version"]
