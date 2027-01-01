<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

class CreateSampleSubmissionKeysTable extends Migration
{
    public function up()
    {
        Schema::create('sample_submission_keys', function (Blueprint $table) {
            $table->bigIncrements('id');
            $table->unsignedBigInteger('user_id');
            $table->char('submission_key', 36);
            $table->char('payload_hash', 64);
            // Sin llave foránea: la muestra se puede eliminar y la clave debe seguir recordándola
            $table->unsignedBigInteger('sample_id')->nullable();
            $table->timestamps();

            // Impide dos muestras con la misma clave aunque las peticiones lleguen a la vez
            $table->unique(['user_id', 'submission_key']);
            $table->foreign('user_id')->references('id')->on('users')->onDelete('cascade');
        });
    }

    public function down()
    {
        Schema::dropIfExists('sample_submission_keys');
    }
}
