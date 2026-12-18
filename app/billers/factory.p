_REGISTRY: dict[str, type] = {}

def register(code: str):
    def deco(cls):
        _REGISTRY[code] = cls
        return cls
    return deco

def create_adapter(code: str, settings: dict):
    return _REGISTRY[code](**settings["billers"][code])
