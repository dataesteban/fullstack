/**
 * First we will load all of this project's JavaScript dependencies which
 * includes Vue and other libraries. It is a great starting point when
 * building robust, powerful web applications using Vue and Laravel.
 */

 const { xor } = require('lodash');

 require('./bootstrap');
 
 window.Vue = require('vue');
 
 /**
  * The following block of code may be used to automatically register your
  * Vue components. It will recursively scan this directory for the Vue
  * components and automatically register them with their "basename".
  *
  * Eg. ./components/ExampleComponent.vue -> <example-component></example-component>
  */
 
 // const files = require.context('./', true, /\.vue$/i)
 // files.keys().map(key => Vue.component(key.split('/').pop().split('.')[0], files(key).default))
 
 Vue.component('example-component', require('./components/ExampleComponent.vue').default);
 
 /**
  * Next, we will create a fresh Vue application instance and attach it to
  * the page. Then, you may begin adding components to this application
  * or customize the JavaScript scaffolding to fit your unique needs.
  */
 
 Vue.component('mostrar-btn', {
     props: ['id_muestra', 'es_admin'],
     data: function () {
 
         return {
            respuesta_consulta: 0
 
         }
 
     },
     template: `
     <div class="btn-group">
         <a v-if="es_admin === 'true'" class="btn btn-danger" v-on:click="eliminarMuestra(id_muestra)"
            title="Eliminar muestra" data-toggle="tooltip" data-placement="top">
             <i class="bi bi-trash"></i>
         </a>
         <a class="btn btn-secondary" :href="'/registro_resultado_muestra/'+id_muestra"
            title="Registrar resultado" data-toggle="tooltip" data-placement="top">
             <i class="bi bi-clipboard-plus"></i>
         </a>
     </div>
     `,
     methods: {
         consultarResultado_c: function (id_muestra) {
 
             axios.get('/consultarResultado/' + id_muestra).then((respuesta) => {
 
                 console.log("respuesta.data: " + respuesta.data)
 
                 this.respuesta_consulta = respuesta.data
 
             });
 
         }
 
     },
     mounted() {
 
         this.consultarResultado_c(this.id_muestra)
 
     }
 })
 
 const app = new Vue({
     el: '#app',
     data: {
 
         id_departamento: 0,
 
         departamentos: [],
 
         municipios: [],
 
         contador: 0,
 
         departamento: '',
         textoMuestra: '',
 
         tomaMuestra: [],
 
         respuesta_consulta: 0,
 
         index: '',
 
         id_unidad: 0,
 
         contador: 0,
 
         unidad: [],
 
         textoUsuario: '',
 
         textoEncargado: '',
 
         encargado_muestra: [],
 
         usuario_cliente: [],
 
         textoParametro: '',
 
         parametro: [],
 
         textoAnalisis: '',
 
         analisis: [],
 
         textoUsers: '',
 
         users: [],
 
         textoResultado: '',

         resultado: [],

         docMuestra: '',
         nombreClienteMuestra: ''
     },
     methods: {
 
         counsultarDepartamentos: function () {
             axios.get('http://127.0.0.1:8000/departamento/').then((respuesta) => {
 
                 this.departamentos = respuesta.data;
 
             });
         },


         consultarMunicipiosDepartamento: function () {
             axios.get('http://127.0.0.1:8000/municipios/' + this.id_departamento).then((respuesta) => {
 
                 this.municipios = respuesta.data;
 
             });
             this.contador = this.contador + 1;
 
         },
         consultarMunicipios: function () {
             axios.get('http://127.0.0.1:8000/Vista_Municipios/').then((respuesta) => {
                 this.municipios = respuesta.data;
             });
         },
 
         eliminarMuestra: function (id_muestra) {
             var eliminar = confirm("Hey we enserio quieres eliminarme ;(");
             if (eliminar == true) {
                 axios.delete('/tomaMuestras/' + id_muestra).then((respuesta) => {
                     console.log(respuesta);
                     window.location.href = "/tomaMuestras";
                 });
             }
         },
 
         buscarClienteMuestra: function () {
             if (this.docMuestra) {
                 axios.get('/clientePorDocumento/' + this.docMuestra).then((respuesta) => {
                     this.nombreClienteMuestra = respuesta.data.NombreCompleto || 'Cliente no encontrado';
                 });
             }
         },

         buscarMuestra: function () {
             if (this.textoMuestra.length > 0) {
                 axios.get('/buscarMuestra/' + this.textoMuestra).then((respuesta) => {
                     this.tomaMuestra = respuesta.data;
                 });
             } else {
                 axios.get('/buscarMuestra/-').then((respuesta) => {
                     this.tomaMuestra = respuesta.data;
                 });
             }
         },
 
         arregloNombreUnidad: function () {
 
             axios.get('/unidad/').then((respuesta) => {
 
                 this.unidad = respuesta.data;
             });
             this.contador = this.contador + 1;
         },
 
         eliminarEncargado: function (id_encargado) {
             var eliminar = confirm("Desea Eliminar Este Registro?");
             if (eliminar == true) {
                 axios.delete('/encargado_muestra/' + id_encargado).then((respuesta) => {
                     window.location.href = "/encargado_muestra/";
                 });
             }
         },

         eliminarUsuario: function (idCliente) {
             var eliminar = confirm("Desea Eliminar Este Registro?");
             if (eliminar == true) {
                 axios.delete('/usuario_cliente/' + idCliente).then((respuesta) => {
                     window.location.href = "/usuario_cliente/";
                 });
             }
         },
        desactivar: function (idCliente) {
            var confirmar = confirm("Desea Deshabilitar Este Usuario?");
            if (confirmar == true) {
                axios.post('/desactivar/' + idCliente).then((respuesta) => {
                    window.location.href = "/users/";
                }).catch((error) => {
                    alert(error.response.data.error);
                });
            }
        },
        activar: function (idCliente) {
            var confirmar = confirm("Desea Habilitar Este Usuario?");
            if (confirmar == true) {
                axios.post('/desactivar/' + idCliente).then((respuesta) => {
                    window.location.href = "/users/";
                }).catch((error) => {
                    alert(error.response.data.error);
                });
            }
        },
 
         eliminarParametro: function (id_parametro) {
             var eliminar = confirm("Desea Eliminar Este Registro?");
             if (eliminar == true) {
                 axios.delete('/parametro/' + id_parametro).then((respuesta) => {
                     window.location.href = "/parametro/";
                 });
             }
         },
 
         eliminarAnalisis: function (id_analisis) {
             var eliminar = confirm("Desea Eliminar Este Registro?");
             if (eliminar == true) {
                 axios.delete('/analisis/' + id_analisis).then((respuesta) => {
                     window.location.href = "/analisis/";
                 });
             }
         },
 
         eliminarUsers: function (id) {
             var eliminar = confirm("Desea Eliminar Este Registro?");
             if (eliminar == true) {
                 axios.delete('/users/' + id).then((respuesta) => {
                     window.location.href = "/users/";
                 }).catch((error) => {
                     alert(error.response.data.error);
                 });
             }
         },
 
         eliminarResultado: function (id_resultado) {
             var eliminar = confirm("Desea Eliminar Este Registro?");
             if (eliminar == true) {
                 axios.delete('/resultado/' + id_resultado).then((respuesta) => {
                     window.location.href = "/resultado/";
                 });
             }
         },
 
         buscarResultado: function () {
 
             if (this.textoResultado.length > 0) {
                 axios.get('/resultadoBuscar/' + this.textoResultado).then((respuesta) => {
                     this.resultado = respuesta.data;
                 });
             } else {
                 axios.get('/resultadoBuscar/-').then((respuesta) => {
                     this.resultado = respuesta.data;
                 });
             }
         },
 
         buscarUsers: function () {
 
             if (this.textoUsers.length > 0) {
                 axios.get('/usersBuscar/' + this.textoUsers).then((respuesta) => {
                     this.users = respuesta.data;
                 });
             } else {
                 axios.get('/usersBuscar/-').then((respuesta) => {
                     this.users = respuesta.data;
                 });
             }
         },
 
         buscarAnalisis: function () {
 
             if (this.textoAnalisis.length > 0) {
                 axios.get('/analisisBuscar/' + this.textoAnalisis).then((respuesta) => {
                     this.analisis = respuesta.data;
                 });
             } else {
                 axios.get('/analisisBuscar/-').then((respuesta) => {
                     this.analisis = respuesta.data;
                 });
             }
         },
 
         buscarParametro: function () {
 
             if (this.textoParametro.length > 0) {
                 axios.get('/parametroBuscar/' + this.textoParametro).then((respuesta) => {
                     this.parametro = respuesta.data;
                 });
             } else {
                 axios.get('/parametroBuscar/-').then((respuesta) => {
                     this.parametro = respuesta.data;
                 });
             }
         },
 
 
         buscarEncargado: function () {
             if (this.textoEncargado.length > 0) {
                 axios.get('/encargado_muestraBuscar/' + this.textoEncargado).then((respuesta) => {
                     this.encargado_muestra = respuesta.data;
                 });
             } else {
                 axios.get('/encargado_muestraBuscar/-').then((respuesta) => {
                     this.encargado_muestra = respuesta.data;
                 });
             }
         },

         buscarUsuario: function () {
             if (this.textoUsuario.length > 0) {
                 axios.get('/usuario_clienteBuscar/' + this.textoUsuario).then((respuesta) => {
                     this.usuario_cliente = respuesta.data;
                 });
             } else {
                 axios.get('/usuario_clienteBuscar/-').then((respuesta) => {
                     this.usuario_cliente = respuesta.data;
                 });
             }
         },
 
 
 
     },
     mounted() {
         this.arregloNombreUnidad()
         this.buscarParametro()
         this.buscarEncargado()
         this.buscarUsuario()
         this.buscarAnalisis()
         this.buscarUsers()
         this.buscarResultado()
         this.counsultarDepartamentos()
         this.consultarMunicipios()
         this.buscarMuestra()
     }
 
 });
 