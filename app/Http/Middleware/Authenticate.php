<?php

namespace App\Http\Middleware;

use App\Http\SignedInMarker;
use App\Presenters\Notice;
use Illuminate\Auth\Middleware\Authenticate as Middleware;

class Authenticate extends Middleware
{
    /**
     * Get the path the user should be redirected to when they are not authenticated.
     *
     * @param  \Illuminate\Http\Request  $request
     * @return string|null
     */
    protected function redirectTo($request)
    {
        if (! $request->expectsJson()) {
            if (SignedInMarker::exists($request)) {
                $request->session()->flash('sessionEnded', Notice::SESSION);
                SignedInMarker::forget();
            }

            return route('login');
        }
    }
}
