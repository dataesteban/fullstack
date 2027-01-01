"""Informe PDF y exportación a Excel: se descargan y se abren desde la app."""

from h2olab.core import notices

from .files import build_report_name, open_file, save_download

EXCEL_NAME = "Resultados.xlsx"
SAVE_FAILED = "No se pudo guardar el archivo en la carpeta de descargas."


def download_report(view, result_id, button=None):
    def fetch():
        return view.ctx.api.get_report(result_id)

    _download(view, fetch, build_report_name(result_id), button, f"report:{result_id}")


def export_results(view, button=None):
    _download(view, view.ctx.api.export_results, EXCEL_NAME, button, "export")


def _download(view, fetch, filename, button, key):
    def save(content):
        try:
            path = save_download(content, filename)
        except OSError:
            view.window.notify(notices.Notice(notices.RULE, SAVE_FAILED))
            return
        opened = open_file(path)
        hint = "" if opened else " Ábralo desde la carpeta de descargas."
        view.window.succeed(f"Archivo guardado: {path.name}.{hint}")

    view.request(fetch, save, key=key, button=button)
