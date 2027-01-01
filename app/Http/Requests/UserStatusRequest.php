<?php

namespace App\Http\Requests;

class UserStatusRequest extends AppFormRequest
{
    public function rules()
    {
        return ['estado' => 'required|integer|in:0,1'];
    }
}
