<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Schema;

/**
 * Deja la tabla parametros con los límites y puntajes de la Resolución 2115 de 2007.
 *
 * Los límites siguen siendo texto (la columna ya lo era) y admiten decimales con punto.
 */
class AddIrcaToParametrosTable extends Migration
{
    /** nom_bd => [mínimo, máximo, puntaje IRCA] */
    private const RESOLUTION_LIMITS = [
        'conductividad' => ['0', '1000', null],
        'cloro' => ['0.3', '2.0', 15],
        'turbiedad' => ['0', '2', 15],
        'color' => ['0', '15', 6],
        'coliformes' => ['0', '0', 15],
        'ecoli' => ['0', '0', 25],
        'ph' => ['6.5', '9.0', 1.5],
    ];

    /** Límites que tenía la base antes de esta migración, para revertirla. */
    private const PREVIOUS_LIMITS = [
        'conductividad' => ['0', '6'],
        'cloro' => ['1', '3'],
        'turbiedad' => ['1', '7'],
        'color' => ['1', '4'],
        'coliformes' => ['1', '9'],
        'ecoli' => ['5', '6'],
    ];

    public function up()
    {
        Schema::table('parametros', function (Blueprint $table) {
            $table->decimal('puntaje_irca', 4, 1)->nullable()->after('maximo');
        });

        if (! DB::table('parametros')->where('nom_bd', 'ph')->exists()) {
            DB::table('parametros')->insert([
                'Nom_parametro' => 'pH (in situ)',
                'nom_bd' => 'ph',
                'Unidad_medida' => 'PH',
                'metodo' => 'Electrometrico',
                'minimo' => '6.5',
                'maximo' => '9.0',
                'created_at' => now(),
            ]);
        }

        foreach (self::RESOLUTION_LIMITS as $key => [$minimum, $maximum, $score]) {
            DB::table('parametros')->where('nom_bd', $key)->update([
                'minimo' => $minimum,
                'maximo' => $maximum,
                'puntaje_irca' => $score,
                'updated_at' => now(),
            ]);
        }
    }

    public function down()
    {
        DB::table('parametros')->where('nom_bd', 'ph')->delete();

        foreach (self::PREVIOUS_LIMITS as $key => [$minimum, $maximum]) {
            DB::table('parametros')->where('nom_bd', $key)->update(['minimo' => $minimum, 'maximo' => $maximum]);
        }

        Schema::table('parametros', function (Blueprint $table) {
            $table->dropColumn('puntaje_irca');
        });
    }
}
