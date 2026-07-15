from fastapi.templating import Jinja2Templates as _Jinja2Templates


class _TemplatesWrapper:
    def __init__(self, directory: str):
        self._inner = _Jinja2Templates(directory=directory)

    def TemplateResponse(self, name: str, context: dict, status_code: int = 200, **kwargs):
        request = context.pop("request")
        return self._inner.TemplateResponse(
            request=request,
            name=name,
            context=context,
            status_code=status_code,
            **kwargs,
        )

    def __getattr__(self, name: str):
        return getattr(self._inner, name)


templates = _TemplatesWrapper("app/templates")
