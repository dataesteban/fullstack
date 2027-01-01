<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

/** Los resultados históricos quedan en null ("sin calcular") hasta que alguien los edite. */
class AddIrcaToResultadoTable extends Migration
{
    public function up()
    {
        Schema::table('resultado', function (Blueprint $table) {
            $table->string('ph', 15)->nullable()->after('ecoli');
            $table->decimal('irca', 4, 1)->nullable()->after('ph');
            $table->string('nivel_riesgo', 30)->nullable()->after('irca');
        });
    }

    public function down()
    {
        Schema::table('resultado', function (Blueprint $table) {
            $table->dropColumn(['ph', 'irca', 'nivel_riesgo']);
        });
    }
}
