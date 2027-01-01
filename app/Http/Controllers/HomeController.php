<?php

namespace App\Http\Controllers;

use App\Services\SampleOverview;

/** Tablero de muestras por estado. */
class HomeController extends Controller
{
    private const RECENT_LIMIT = 4;
    private const PENDING_LIMIT = 8;

    public function index(SampleOverview $overview)
    {
        $samples = $overview->findAll();
        $pending = $overview->filterByState($samples, SampleOverview::PENDING);
        $unsuitable = $overview->filterByState($samples, SampleOverview::UNSUITABLE);

        return view('home', [
            'pendingCount' => $pending->count(),
            'analyzedCount' => $overview->filterByState($samples, SampleOverview::WITH_RESULT)->count(),
            'unsuitableCount' => $unsuitable->count(),
            'oldestPending' => $pending->sortBy('fecha_muestreo')->take(self::PENDING_LIMIT),
            'recentUnsuitable' => $unsuitable->sortByDesc('fecha_resultado')->take(self::RECENT_LIMIT),
        ]);
    }
}
