<?php

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use Illuminate\Http\Request;

abstract class ApiController extends Controller
{
    /** Filtra con LIKE en cualquiera de las columnas cuando llega ?buscar=. */
    protected function applySearch($query, Request $request, array $columns)
    {
        $term = trim((string) $request->query('buscar'));
        if ($term === '') {
            return $query;
        }
        $pattern = '%' . addcslashes($term, '%_\\') . '%';

        return $query->where(function ($group) use ($columns, $pattern) {
            foreach ($columns as $column) {
                $group->orWhere($column, 'like', $pattern);
            }
        });
    }

    protected function respond($data, int $status = 200)
    {
        return response()->json(['data' => $data], $status);
    }
}
