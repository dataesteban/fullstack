"""Lista y detalle de muestras."""

from kivy.metrics import dp
from kivy.uix.gridlayout import GridLayout

from ...core import roles, samples
from ...core.formats import format_date, format_time
from ...core.results import describe_level
from .. import widgets
from .base import Screen, fill_list


def make_sample_row(ctx, sample, level=None):
    """Fila de muestra: abre su resultado si lo tiene, o la muestra."""
    result = sample.get("result")
    level = level or describe_level(result)
    name = sample.get("NombreCompleto") or f"Documento {sample['documento']}"
    place = ", ".join(part for part in (sample.get("punto_muestreo"), sample.get("CiuNombre")) if part)

    def open_it():
        if result:
            ctx.nav.open("result", result_id=result["id_resultado"])
        else:
            ctx.nav.open("sample", sample_id=sample["id_muestra"])

    chip = widgets.Chip(level.label, level.icon, level.key)
    return widgets.ListRow(f"#{sample['id_muestra']} {name}", place, chip, open_it,
                           test_id=f"sample-{sample['id_muestra']}")


class SampleListScreen(Screen):
    title = "Muestras"
    tab = "samples"

    def list_actions(self):
        if not roles.is_admin(self.ctx.user):
            return []
        return [("plus", lambda: self.ctx.nav.open("sample_form"), "new-sample")]

    def on_enter(self):
        self.load(lambda: samples.load_overview(self.ctx.api), self._show)

    def _show(self, overview):
        self._overview = overview
        self.params.setdefault("filter", samples.FILTER_ALL)
        search = widgets.TextField("Buscar cliente, punto, documento o número", self.params.get("search", ""),
                                   on_change=self._search, test_id="search")
        self.page.add(search)
        self.chips = GridLayout(cols=2, spacing=dp(6), size_hint_y=None, height=dp(102))
        self.page.add(self.chips)
        self.results = widgets.Stack(gap=10)
        self.page.add(self.results)
        self._draw()

    def _search(self, text):
        self.params["search"] = text
        self.schedule_search(self._draw_list)

    def _select(self, state):
        self.params["filter"] = state
        self._draw()

    def _draw(self):
        self.chips.clear_widgets()
        for state, label in samples.FILTERS:
            kind = "primary" if state == self.params["filter"] else "normal"
            self.chips.add_widget(widgets.ThemedButton(label, lambda state=state: self._select(state), kind=kind,
                                                 test_id=f"filter-{state}"))
        self._draw_list()

    def _draw_list(self):
        found = samples.filter_samples(self._overview, self.params["filter"], self.params.get("search", ""))
        fill_list(self.results, found, lambda item: make_sample_row(self.ctx, item),
                  "No hay muestras que coincidan.")


class SampleDetailScreen(Screen):
    tab = "samples"
    has_back = True

    def __init__(self, ctx, params):
        super().__init__(ctx, params)
        self.title = f"Muestra #{params['sample_id']}"

    def on_enter(self):
        self.load(self._fetch, self._show)

    def _fetch(self):
        sample = self.ctx.api.get_sample(self.params["sample_id"])
        return samples.build_overview([sample], self.ctx.api.list_results())[0]

    def _show(self, sample):
        result = sample["result"]
        level = describe_level(result)
        self.page.add(widgets.Chip(level.label, level.icon, level.key))
        place = ", ".join(part for part in (sample.get("CiuNombre"), sample.get("DepNombre")) if part)
        pairs = [
            ("Cliente", sample.get("NombreCompleto")), ("Documento", sample.get("documento")),
            ("Punto", sample.get("punto_muestreo")), ("Tipo", sample.get("tipo_muestra")),
            ("Lugar", place), ("Dirección", sample.get("direccion")),
            ("Muestreo", _describe_moment(sample, "fecha_muestreo", "hora_muestreo")),
            ("Recepción", _describe_moment(sample, "fecha_rrecepcion", "hora_rrecepcion")),
            ("GPS", f"{sample.get('latitud')}, {sample.get('longitud')}"),
            ("Altitud", f"{sample.get('altitud')} m"),
        ]
        pairs += [(label, sample[name]) for name, label in samples.OPTIONAL_FIELDS if sample.get(name)]
        self.page.add(widgets.Details(pairs))
        self._add_actions(sample, result)

    def _add_actions(self, sample, result):
        sample_id = sample["id_muestra"]
        if result:
            self.page.add(widgets.ThemedButton(
                "Ver resultado", lambda: self.ctx.nav.open("result", result_id=result["id_resultado"]),
                "eye-outline", "primary", "view-result"))
        else:
            self.page.add(widgets.ThemedButton(
                "Registrar resultado", lambda: self.ctx.nav.open("result_form", sample_id=sample_id),
                "clipboard-check-outline", "primary", "new-result"))
        self.page.add(widgets.ThemedButton("Editar muestra", lambda: self.ctx.nav.open("sample_form", sample=sample),
                                     "pencil-outline", test_id="edit-sample"))
        if roles.is_admin(self.ctx.user):
            button = widgets.ThemedButton("Eliminar muestra", lambda: self._delete(sample_id, button),
                                          "trash-can-outline", "danger", "delete-sample")
            self.page.add(button)
            self.follow(f"delete-sample-{sample_id}", lambda _result: self.ctx.nav.drop("sample_id", sample_id),
                        button=button, busy_text="Eliminando...")

    def _delete(self, sample_id, button):
        self.confirm_delete(
            "¿Eliminar la muestra?", f"Se eliminará la muestra #{sample_id}. No se puede deshacer.",
            f"delete-sample-{sample_id}", lambda: self.ctx.api.delete_sample(sample_id),
            lambda: self.ctx.nav.drop("sample_id", sample_id), button=button)


def _describe_moment(sample, date_key, time_key):
    return f"{format_date(sample.get(date_key))} {format_time(sample.get(time_key))}"
