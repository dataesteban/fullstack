// Cada página trae marcado solo lo que necesita: aquí se activa lo que esté presente.
require('./modules/shell').init();
require('./modules/notify').showPending();
require('./modules/record-list').init();
require('./modules/record-dialog').init();
require('./modules/actions').init();
require('./modules/sample-form').init();
require('./modules/result-preview').init();
require('./modules/mail-form').init();
require('./modules/form-submit').init();
require('./modules/downloads').init();
