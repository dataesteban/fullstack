<?php

namespace App\Http\Requests;

class SearchRequest extends AppFormRequest
{
    protected function queryRules(): array
    {
        return ['buscar' => 'nullable|string|max:100'];
    }
}
