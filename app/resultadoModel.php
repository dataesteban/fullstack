<?php

namespace App;

use Illuminate\Database\Eloquent\Model;

class resultadoModel extends Model
{
    protected $primaryKey = 'id_resultado';
    protected $table = "resultado";
    
    // public function muestra(){
        
    //     return $this->belongsTo('App\muestraModel', 'id_muestra', 'id_muestra');
        
    // }
    
}
