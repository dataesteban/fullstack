<?php

namespace App\Http\Controllers\Api;

use App\Http\Requests\RecordRequest;
use App\Http\Requests\SearchRequest;
use App\Services\CatalogService;
use Illuminate\Database\Eloquent\Model;

/** CRUD común de los catálogos que solo se diferencian en modelo, solicitud, servicio y búsqueda. */
abstract class CatalogController extends ApiController
{
    abstract protected function newModel(): Model;

    /** Clase de AppFormRequest que valida el alta y la edición. */
    abstract protected function requestClass(): string;

    abstract protected function service(): CatalogService;

    abstract protected function searchColumns(): array;

    public function index(SearchRequest $request)
    {
        $model = $this->newModel();
        $query = $this->applySearch($model->newQuery(), $request, $this->searchColumns());

        return $this->respond($query->orderBy($model->getKeyName(), 'desc')->get());
    }

    public function show($id, RecordRequest $request)
    {
        return $this->respond($this->find($id));
    }

    public function store()
    {
        $data = $this->validateInput();

        return $this->respond($this->save($this->newModel(), $data), 201);
    }

    public function update($id)
    {
        // Primero se valida (header, path, query, body) y después se busca el registro
        $data = $this->validateInput();

        return $this->respond($this->save($this->find($id), $data));
    }

    public function destroy($id, RecordRequest $request)
    {
        $this->service()->delete($this->find($id));

        return response()->json(null, 204);
    }

    private function find($id): Model
    {
        return $this->newModel()->newQuery()->findOrFail($id);
    }

    /** Al resolver la solicitud, el contenedor ejecuta su validación. */
    private function validateInput(): array
    {
        return app($this->requestClass())->validated();
    }

    private function save(Model $record, array $data): Model
    {
        return $this->service()->save($record, $data)->fresh();
    }
}
