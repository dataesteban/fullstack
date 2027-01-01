<?php

namespace App\Http\Controllers\Api;

use App\Http\Requests\RecordRequest;
use App\Http\Requests\SearchRequest;
use App\Http\Requests\UserRequest;
use App\Http\Requests\UserStatusRequest;
use App\Services\UserService;
use App\User;

class UserController extends ApiController
{
    private $users;

    public function __construct(UserService $users)
    {
        $this->users = $users;
    }

    public function index(SearchRequest $request)
    {
        $query = $this->applySearch(User::query(), $request, ['name', 'email']);

        return $this->respond($query->orderBy('id', 'desc')->get());
    }

    public function show($id, RecordRequest $request)
    {
        return $this->respond(User::findOrFail($id));
    }

    public function store(UserRequest $request)
    {
        return $this->respond($this->users->save(new User(), $request->validated())->fresh(), 201);
    }

    public function update($id, UserRequest $request)
    {
        return $this->respond($this->users->save(User::findOrFail($id), $request->validated())->fresh());
    }

    public function changeStatus($id, UserStatusRequest $request)
    {
        $status = (int) $request->validated()['estado'];

        return $this->respond($this->users->changeStatus($request->user(), User::findOrFail($id), $status)->fresh());
    }

    public function destroy($id, RecordRequest $request)
    {
        $this->users->delete($request->user(), User::findOrFail($id));

        return response()->json(null, 204);
    }
}
