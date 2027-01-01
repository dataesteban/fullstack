<?php

namespace App\Http\Controllers\Auth;

use App\Http\Controllers\Controller;
use App\Http\SignedInMarker;
use App\Providers\RouteServiceProvider;
use App\Services\LoginThrottle;
use App\Services\PasswordCheck;
use Illuminate\Foundation\Auth\AuthenticatesUsers;
use Illuminate\Http\Request;
use Illuminate\Http\Response;
use Illuminate\Support\Facades\Lang;
use Illuminate\Validation\ValidationException;

class LoginController extends Controller
{
    /*
    |--------------------------------------------------------------------------
    | Login Controller
    |--------------------------------------------------------------------------
    |
    | This controller handles authenticating users for the application and
    | redirecting them to your home screen. The controller uses a trait
    | to conveniently provide its functionality to your applications.
    |
    */

    use AuthenticatesUsers;

    private $retrySeconds = 0;

    /**
     * Where to redirect users after login.
     *
     * @var string
     */
    protected $redirectTo = RouteServiceProvider::HOME;

    /**
     * Create a new controller instance.
     *
     * @return void
     */
    public function __construct()
    {
        $this->middleware('guest')->except('logout');
    }

    /** El cupo de intentos es el mismo de la API: ver LoginThrottle. Cuenta antes de evaluar la clave. */
    protected function hasTooManyLoginAttempts(Request $request)
    {
        $this->retrySeconds = app(LoginThrottle::class)
            ->reserveAttempt((string) $request->input($this->username()), (string) $request->ip());

        return $this->retrySeconds > 0;
    }

    /** El intento fallido ya quedó contado. */
    protected function incrementLoginAttempts(Request $request)
    {
    }

    protected function clearLoginAttempts(Request $request)
    {
        app(LoginThrottle::class)
            ->releaseAttempt((string) $request->input($this->username()), (string) $request->ip());
    }

    protected function sendLockoutResponse(Request $request)
    {
        throw ValidationException::withMessages([
            $this->username() => [Lang::get('auth.throttle', [
                'seconds' => $this->retrySeconds, 'minutes' => ceil($this->retrySeconds / 60),
            ])],
        ])->status(Response::HTTP_TOO_MANY_REQUESTS);
    }

    /** Sin cuenta activa con ese correo se tarda lo mismo que con una clave errada. */
    protected function attemptLogin(Request $request)
    {
        $credentials = $this->credentials($request);
        if ($this->guard()->getProvider()->retrieveByCredentials($credentials) === null) {
            return app(PasswordCheck::class)->matches(null, (string) $credentials['password']);
        }

        return $this->guard()->attempt($credentials, $request->filled('remember'));
    }

    /**
     * Impide que un usuario deshabilitado (estado = 1) inicie sesión.
     */
    protected function credentials(Request $request)
    {
        return $request->only($this->username(), 'password') + ['estado' => 0];
    }

    /** La página envía el ingreso por detrás: se le responde a dónde ir. */
    protected function authenticated(Request $request, $user)
    {
        SignedInMarker::remember();
        if (! $request->expectsJson()) {
            return null;
        }

        return response()->json(['redirect' => redirect()->intended($this->redirectPath())->getTargetUrl()]);
    }

    protected function loggedOut(Request $request)
    {
        SignedInMarker::forget();
    }
}
