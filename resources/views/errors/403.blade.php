@extends('errors::minimal')

@section('title', 'Sin permiso')
@section('code', '403')
@section('message', $exception instanceof \App\Exceptions\BusinessException ? $exception->getMessage() : 'No tiene permiso para esta acción.')
