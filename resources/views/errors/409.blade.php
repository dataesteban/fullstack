@extends('errors::minimal')

@section('title', 'No se puede')
@section('code', '409')
@section('message', $exception instanceof \App\Exceptions\BusinessException ? $exception->getMessage() : 'La operación entra en conflicto con los datos actuales.')
