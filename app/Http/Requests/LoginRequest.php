<?php

namespace App\Http\Requests;

class LoginRequest extends AppFormRequest
{
    public function rules()
    {
        return ['email' => 'required|string', 'password' => 'required|string'];
    }
}
