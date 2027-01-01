@extends('errors::minimal')

@section('title', 'Problema')
@section('code', '500')
@section('message', \App\Presenters\Notice::describeServerFailure())
