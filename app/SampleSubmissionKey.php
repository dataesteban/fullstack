<?php

namespace App;

use Illuminate\Database\Eloquent\Model;

/** Clave de un envío de muestra ya recibido. */
class SampleSubmissionKey extends Model
{
    protected $table = 'sample_submission_keys';
    protected $fillable = ['user_id', 'submission_key', 'payload_hash'];
}
