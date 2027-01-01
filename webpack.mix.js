const mix = require('laravel-mix');

// Las fuentes se copian tal cual y la hoja de estilos las pide con rutas relativas
mix.options({ processCssUrls: false });

mix.js('resources/js/app.js', 'public/js')
    .sass('resources/sass/app.scss', 'public/css')
    .copy('docs/diseno/fuentes', 'public/fonts')
    .version();
