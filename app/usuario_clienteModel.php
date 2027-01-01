<?php

namespace App;

use Illuminate\Database\Eloquent\Model;

class usuario_clienteModel extends Model
{
    protected $primaryKey = 'idCliente';
    protected $table = "usuario_cliente";
    protected $fillable = ['documento', 'NombreCompleto', 'Genero', 'Correo', 'Telefono'];


}
