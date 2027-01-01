<?php

namespace Tests\Feature;

use DOMDocument;
use DOMXPath;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Route;
use Tests\DatabaseTestCase;

/** Vistas dentro de Vue, aviso de cliente nuevo y controladores sin rutas. */
class ReviewFixesWebTest extends DatabaseTestCase
{
    /** Si Vue lo compilara, se evaluaría como código. */
    private const PAYLOAD = '{{7*7}}';

    public function testStoredTextIsNeverLeftForVueToCompile()
    {
        $admin = $this->createUser(self::ADMIN);
        $admin->forceFill(['name' => self::PAYLOAD])->save();
        $uris = $this->storeRecordsWithPayload($admin);

        foreach ($uris as $uri) {
            $html = $this->actingAs($admin)->get($uri)->assertOk()->getContent();

            $this->assertSame([], $this->findCompilablePayloads($html), "Vue compilaría datos en $uri");
        }
    }

    /** @dataProvider listViews */
    public function testListViewsStillLetVueRender(string $uri)
    {
        $html = $this->actingAs($this->createUser(self::ADMIN))->get($uri)->assertOk()->getContent();

        $this->assertStringNotContainsString('<main class="py-4"  v-pre', $html);
        $this->assertStringContainsString('v-for=', $html);
    }

    public function listViews(): array
    {
        return [
            ['/tomaMuestras'], ['/resultado'], ['/users'], ['/usuario_cliente'], ['/parametro'],
            ['/encargado_muestra'],
        ];
    }

    public function testNewClientNoticeIsHiddenUntilTheDocumentIsUnknown()
    {
        $this->createSample();

        $page = $this->actingAs($this->createUser(self::ADMIN))->get('/tomaMuestraAgregar');

        // Sin clases: las de Bootstrap que fijan display anulan el atributo hidden
        $page->assertSee('<div id="new-client-notice"  hidden >', false)
            ->assertSee('<noscript>', false);
    }

    public function testEditingASampleLocksTheNameOfAnExistingClient()
    {
        $sampleId = $this->createSample();

        $this->actingAs($this->createUser(self::ADMINISTRATIVE))->get("/tomaMuestras/$sampleId")
            ->assertSee('<div id="new-client-notice"  hidden >', false)
            ->assertSee(' disabled >', false);
    }

    public function testWebEditDoesNotRenameAnotherClient()
    {
        $sampleId = $this->createSample();
        $this->createSample(['documento' => 900002, 'NombreCompleto' => 'PRUEBA Victima']);

        $this->actingAs($this->createUser(self::ADMINISTRATIVE))
            ->put("/tomaMuestras/$sampleId", $this->sampleData(['documento' => 900002]))
            ->assertRedirect('/tomaMuestras');

        $this->assertSame(
            'PRUEBA Victima',
            DB::table('usuario_cliente')->where('documento', 900002)->value('NombreCompleto')
        );
    }

    public function testPasswordConfirmationMessageIsInSpanish()
    {
        $this->actingAs($this->createUser(self::ADMIN))->post('/register', [
            'name' => 'PRUEBA', 'email' => 'prueba.confirma@example.com', 'Tipo_usuario' => 2,
            'password' => 'PRUEBA-clave-123', 'password_confirmation' => 'PRUEBA-otra-123',
        ])->assertSessionHasErrors([
            'password_confirmation' => 'El campo confirmación de la contraseña debe coincidir con contraseña.',
        ]);
    }

    public function testEveryValidationRuleHasASpanishMessage()
    {
        $keys = [
            'required', 'string', 'integer', 'numeric', 'in', 'email', 'date_format', 'regex', 'unique', 'exists',
            'same', 'confirmed', 'file', 'uploaded', 'digits_between', 'between.numeric',
            'max.string', 'max.numeric', 'max.file', 'min.string', 'min.numeric',
        ];
        $used = $this->collectUsedRules();

        $this->assertSame([], array_diff($used, array_map(function ($key) {
            return explode('.', $key)[0];
        }, $keys)), 'Hay reglas sin revisar en esta prueba');
        foreach ($keys as $key) {
            $this->assertTrue(app('translator')->has("validation.$key", 'es', false), "Falta validation.$key");
        }
    }

    public function testEveryControllerHasARoute()
    {
        $routed = [];
        foreach (Route::getRoutes() as $route) {
            $routed[] = strtolower(class_basename(explode('@', $route->getActionName())[0]));
        }
        $abstract = ['controller', 'apicontroller', 'catalogcontroller'];

        $files = array_merge(
            glob(app_path('Http/Controllers/*.php')),
            glob(app_path('Http/Controllers/*/*.php'))
        );
        foreach ($files as $file) {
            $name = strtolower(basename($file, '.php'));
            $this->assertTrue(in_array($name, array_merge($routed, $abstract), true), "$name no tiene rutas");
        }
    }

    /** Nombres de las reglas de texto que declaran las solicitudes. */
    private function collectUsedRules(): array
    {
        $used = [];
        foreach (glob(app_path('Http/Requests/*Request.php')) as $file) {
            preg_match_all(
                '/(?<=[\'|])(required|string|integer|numeric|in|email|date_format|regex|unique|exists|same|confirmed'
                . '|file|digits_between|between|max|min|nullable|sometimes|[a-z]+_[a-z]+)(?=[\'|:])/',
                file_get_contents($file),
                $matches
            );
            $used = array_merge($used, $matches[1]);
        }
        $fieldsAndKeys = ['fecha_rrecepcion', 'hora_rrecepcion', 'fecha_muestreo', 'hora_muestreo',
            'punto_muestreo', 'tipo_muestra', 'id_departamento', 'id_municipio', 'id_muestra', 'id_parametro',
            'fecha_resultado', 'id_resultado', 'nom_bd', 'puntaje_irca', 'password_confirmation', 'usuario_cliente'];

        return array_values(array_diff(array_unique($used), $fieldsAndKeys, ['nullable', 'sometimes']));
    }

    private function storeRecordsWithPayload($admin): array
    {
        $sampleId = $this->createSample([
            'NombreCompleto' => self::PAYLOAD, 'punto_muestreo' => self::PAYLOAD, 'direccion' => self::PAYLOAD,
        ]);
        $supervisorId = DB::table('encargado_muestra')->insertGetId([
            'Nombre_completo' => self::PAYLOAD, 'Cargo' => 'aprendiz', 'Genero' => 'F',
            'Correo' => self::PAYLOAD, 'Telefono' => 1,
        ]);
        $parameterId = DB::table('parametros')->where('nom_bd', 'color')->value('id_parametro');
        $this->actingAs($admin)->post('/v_resultadoStore', [
            'id_muestra' => $sampleId, 'fecha_rrecepcion' => '2026-12-31', (string) $parameterId => '1',
        ]);
        DB::table('parametros')->where('id_parametro', $parameterId)->update(['Nom_parametro' => self::PAYLOAD]);
        DB::table('usuario_cliente')->update(['Correo' => self::PAYLOAD]);
        $resultId = DB::table('resultado')->where('id_muestra', $sampleId)->value('id_resultado');
        $clientId = DB::table('usuario_cliente')->where('documento', 900001)->value('idCliente');

        return [
            '/home', "/vistaTomaMuestras/$sampleId", "/tomaMuestras/$sampleId", "/resultadoVerMas/$sampleId",
            "/resultado/$resultId", "/registro_resultado_muestra/$sampleId", "/users/{$admin->id}",
            "/usuario_cliente/$clientId", "/encargado_muestra/$supervisorId", "/parametro/$parameterId",
            '/tomaMuestras', '/resultado', '/users', '/usuario_cliente', '/parametro', '/encargado_muestra',
        ];
    }

    /** Textos o atributos con el dato que no están bajo un elemento v-pre. */
    private function findCompilablePayloads(string $html): array
    {
        $document = new DOMDocument();
        $previous = libxml_use_internal_errors(true);
        $document->loadHTML('<?xml encoding="utf-8"?>' . $html);
        libxml_clear_errors();
        libxml_use_internal_errors($previous);
        $xpath = new DOMXPath($document);
        $payload = self::PAYLOAD;
        $found = [];
        $query = "//*[@id='app']//text()[contains(., '$payload')] | //*[@id='app']//@*[contains(., '$payload')]";
        foreach ($xpath->query($query) as $node) {
            if ($xpath->query('ancestor-or-self::*[@v-pre]', $node)->length === 0) {
                $found[] = trim($node->nodeValue);
            }
        }

        return $found;
    }
}
