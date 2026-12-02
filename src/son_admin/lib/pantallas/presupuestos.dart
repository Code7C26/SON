import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:son_admin/config/api_config.dart';
import 'package:son_admin/pantallas/armar_presupuesto.dart';
import 'package:son_admin/pantallas/crm.dart';
import 'package:son_admin/pantallas/piezas.dart';
import 'package:son_admin/pantallas/por_presupuestar.dart';
import 'package:son_admin/services/abrir_informe.dart';
import 'package:son_admin/services/api.dart';
import 'package:son_admin/services/sesion.dart';
import 'package:son_admin/theme/tema.dart';
import 'package:son_admin/ui/componentes.dart';

import 'package:son_admin/i18n/idioma.dart';
const List<String> estadosPresupuesto = ['Borrador', 'Enviado', 'Negociando', 'Aceptado', 'Rechazado'];
const List<String> prioridadesPresupuesto = ['baja', 'media', 'alta'];

/// En el tablero, "Enviado" se muestra como "Contactar": ya salió y hay que hacer el seguimiento.
String etiquetaDeColumna(String estado) => estado == 'Enviado' ? 'Contactar' : estado;

Color colorDePrioridad(String? prioridad) => switch (prioridad) {
      'alta' => sonRojo,
      'baja' => sonTextoSuave,
      _ => sonAmbar,
    };

String fechaDia(String? fecha) {
  final partes = (fecha ?? '').split('-');
  if (partes.length != 3) return fecha ?? '';
  return '${partes[2]}/${partes[1]}/${partes[0]}';
}

bool _vencido(Map<String, dynamic> p) {
  final limite = '${p['fechaLimite'] ?? ''}';
  if (limite.length < 10) return false;
  final estado = '${p['estado']}';
  if (estado != 'Enviado' && estado != 'Negociando') return false;
  final hoy = DateTime.now();
  final marca = '${hoy.year}-${hoy.month.toString().padLeft(2, '0')}-${hoy.day.toString().padLeft(2, '0')}';
  return limite.compareTo(marca) < 0;
}

/// Presupuestos: tablero de seguimiento, lista y notas de los técnicos.
class PantallaPresupuestos extends StatefulWidget {
  final VoidCallback? onCambioNotas;
  final bool abrirNotas;

  const PantallaPresupuestos({super.key, this.onCambioNotas, this.abrirNotas = false});

  @override
  State<PantallaPresupuestos> createState() => _PantallaPresupuestosState();
}

class _PantallaPresupuestosState extends State<PantallaPresupuestos> with SingleTickerProviderStateMixin {
  late final TabController _pestanas = TabController(length: 6, vsync: this, initialIndex: widget.abrirNotas ? 2 : 0);
  List<Map<String, dynamic>> _lista = [];
  bool _cargando = true;
  String? _error;
  String _filtro = '';
  final TextEditingController _busqueda = TextEditingController();
  final ScrollController _desplazamientoTablero = ScrollController();

  @override
  void initState() {
    super.initState();
    _busqueda.addListener(() => setState(() {}));
    _pestanas.addListener(() => setState(() {}));
    _cargar();
  }

  @override
  void dispose() {
    _pestanas.dispose();
    _busqueda.dispose();
    _desplazamientoTablero.dispose();
    super.dispose();
  }

  Future<void> _cargar() async {
    if (!_cargando) setState(() => _cargando = true);
    try {
      final respuesta = await apiGet('/api/presupuestos');
      if (!mounted) return;
      if (respuesta.statusCode == 200) {
        setState(() {
          _lista = (json.decode(respuesta.body) as List).map((p) => Map<String, dynamic>.from(p as Map)).toList();
          _error = null;
          _cargando = false;
        });
      } else {
        setState(() {
          _error = mensajeError(respuesta, 'No se pudo leer la lista de presupuestos');
          _cargando = false;
        });
      }
    } catch (_) {
      if (mounted) setState(() { _error = mensajeSinConexion; _cargando = false; });
    }
  }

  Future<void> _abrir({int? id, List<Map<String, dynamic>>? notas}) async {
    final cambiado = await armarPresupuesto(context, id: id, notas: notas);
    if (cambiado && mounted) _cargar();
  }

  Future<void> _ver(Map<String, dynamic> fila) async {
    if (fila['estado'] == 'Borrador') {
      await _abrir(id: (fila['id'] as num).toInt());
      return;
    }
    await showDialog<void>(
      context: context,
      builder: (_) => _DialogoPresupuesto(id: (fila['id'] as num).toInt(), alCambiar: _cargar),
    );
    if (mounted) _cargar();
  }

  Future<void> _eliminar(Map<String, dynamic> fila) async {
    final eliminado = await eliminarPresupuesto(context, id: (fila['id'] as num).toInt(), etiqueta: '${fila['etiqueta']}');
    if (eliminado && mounted) _cargar();
  }

  Future<void> _accionDeTarjeta(Map<String, dynamic> fila, String accion) async {
    if (accion == 'editar') return _abrir(id: (fila['id'] as num).toInt());
    if (accion == 'eliminar') return _eliminar(fila);
    return _mover(fila, accion);
  }

  Future<void> _mover(Map<String, dynamic> fila, String estado) async {
    try {
      final respuesta = await apiSend('PUT', '/api/presupuestos/${fila['id']}/estado', json.encode({'estado': estado}));
      if (!mounted) return;
      if (respuesta.statusCode == 200) {
        _cargar();
      } else {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Tx(mensajeError(respuesta, 'No se pudo mover'))));
      }
    } catch (_) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Tx(mensajeSinConexion)));
    }
  }

  List<Map<String, dynamic>> get _visibles {
    return _lista.where((p) {
      if (_filtro.isNotEmpty && p['estado'] != _filtro) return false;
      return coincideBusqueda('${p['etiqueta']} ${p['cliente']} ${p['estado']} ${p['responsable'] ?? ''}', _busqueda.text);
    }).toList();
  }

  Widget _tarjeta(Map<String, dynamic> p) {
    final estado = '${p['estado']}';
    final mensual = p['totalMensual'] as num? ?? 0;
    final unico = p['totalUnico'] as num? ?? 0;
    return InkWell(
      key: Key('presupuesto_${p['id']}'),
      borderRadius: BorderRadius.circular(14),
      onTap: () => _ver(p),
      child: Container(
        padding: const EdgeInsets.fromLTRB(18, 16, 16, 14),
        decoration: decoracionTarjeta(),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Tx('Nº ${p['etiqueta']}', style: TextStyle(color: sonLightGreen, fontWeight: FontWeight.bold, fontSize: 13, letterSpacing: 0.4)),
                const Spacer(),
                EtiquetaEstado(texto: etiquetaDeColumna(estado), color: colorEstadoPresupuesto(estado)),
              ],
            ),
            const SizedBox(height: 10),
            Tx('${p['cliente']}', maxLines: 2, overflow: TextOverflow.ellipsis, style: TextStyle(color: sonTexto, fontWeight: FontWeight.bold, fontSize: 17, height: 1.25)),
            const SizedBox(height: 8),
            DatoConIcono(icono: Icons.event_outlined, texto: fechaDia('${p['fecha']}')),
            if ('${p['responsable'] ?? ''}'.isNotEmpty) Padding(padding: const EdgeInsets.only(top: 4), child: DatoConIcono(icono: Icons.person_outline, texto: '${p['responsable']}')),
            const Spacer(),
            if (mensual > 0) Tx('Mensual ${pesos(mensual)}', style: TextStyle(color: sonTexto, fontWeight: FontWeight.w600)),
            if (unico > 0) Tx('Pago único ${pesos(unico)}', style: TextStyle(color: sonTextoSuave, fontSize: 13)),
            const SizedBox(height: 8),
            Wrap(spacing: 6, runSpacing: 6, children: [
              EtiquetaEstado(texto: textoDeMargen('${p['nivelMargen']}'), color: colorDeMargen('${p['nivelMargen']}')),
              if (p['facturado'] == true) EtiquetaEstado(texto: 'Facturado', color: sonLightGreen),
              if (_vencido(p)) EtiquetaEstado(texto: 'Vencido', color: sonRojo),
            ]),
          ],
        ),
      ),
    );
  }

  Widget _cuerpoLista() {
    if (_cargando) return const Center(child: CircularProgressIndicator());
    if (_error != null) {
      return Center(child: Column(mainAxisSize: MainAxisSize.min, children: [Tx(_error!, style: TextStyle(color: sonRojo)), const SizedBox(height: 12), OutlinedButton.icon(onPressed: _cargar, icon: const Icon(Icons.refresh), label: const Tx('Reintentar'))]));
    }
    if (_lista.isEmpty) {
      return Center(child: Tx('Todavía no hay presupuestos. Armá el primero con "Nuevo presupuesto".', style: TextStyle(color: sonTextoSuave)));
    }
    final visibles = _visibles;
    if (visibles.isEmpty) return Center(child: Tx('No hay presupuestos con ese filtro.', style: TextStyle(color: sonTextoSuave)));
    return GridView.builder(
      padding: const EdgeInsets.only(bottom: 16),
      gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(maxCrossAxisExtent: 380, mainAxisExtent: 250, crossAxisSpacing: 18, mainAxisSpacing: 18),
      itemCount: visibles.length,
      itemBuilder: (_, i) => _tarjeta(visibles[i]),
    );
  }

  Widget _kpis() {
    final visibles = _visibles;
    int de(String estado) => visibles.where((p) => p['estado'] == estado).length;
    final aceptados = de('Aceptado');
    final rechazados = de('Rechazado');
    final cerrados = aceptados + rechazados;
    final conversion = cerrados == 0 ? null : (aceptados * 100 / cerrados).round();
    final vencidos = visibles.where(_vencido).length;
    Widget ficha(String titulo, String valor, Color color) => Container(
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
            decoration: decoracionTarjeta(),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Tx(titulo, maxLines: 1, overflow: TextOverflow.ellipsis, style: TextStyle(color: sonTextoSuave, fontSize: 12)),
                const SizedBox(height: 4),
                Tx(valor, style: TextStyle(color: color, fontWeight: FontWeight.bold, fontSize: 22)),
              ],
            ),
        );
    final fichas = [
      ficha('Por contactar', '${de('Enviado')}', sonAzul),
      ficha('Negociando', '${de('Negociando')}', sonAmbar),
      ficha('Aceptados', '$aceptados', sonLightGreen),
      ficha('Conversión', conversion == null ? '—' : '$conversion %', sonTexto),
      if (vencidos > 0) ficha('Vencidos', '$vencidos', sonRojo),
    ];
    // Cada ficha necesita unos 140px para que la etiqueta no se corte: si no entran en
    // una fila, pasan a dos columnas.
    return LayoutBuilder(builder: (context, caja) {
      const separacion = 8.0;
      final porFila = caja.maxWidth >= fichas.length * 140 ? fichas.length : 2;
      final ancho = (caja.maxWidth - separacion * (porFila - 1)) / porFila;
      return Wrap(
        spacing: separacion,
        runSpacing: separacion,
        children: [for (final f in fichas) SizedBox(width: ancho, child: f)],
      );
    });
  }

  Widget _columnaTablero(String estado, {required double ancho, bool ultima = false}) {
    final items = _visibles.where((p) => p['estado'] == estado).toList();
    return Container(
      key: Key('columna_$estado'),
      width: ancho,
      margin: EdgeInsets.only(right: ultima ? 0 : 12),
      padding: const EdgeInsets.fromLTRB(10, 10, 10, 8),
      decoration: BoxDecoration(color: sonTarjeta.withValues(alpha: 0.6), borderRadius: BorderRadius.circular(14), border: Border.all(color: sonBorde)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              EtiquetaEstado(texto: etiquetaDeColumna(estado), color: colorEstadoPresupuesto(estado)),
              const Spacer(),
              Tx('${items.length}', style: TextStyle(color: sonTextoSuave, fontWeight: FontWeight.bold)),
            ],
          ),
          const SizedBox(height: 10),
          Expanded(
            child: items.isEmpty
                ? Center(child: Tx('Nada acá', style: TextStyle(color: sonTextoSuave, fontSize: 12.5)))
                : ListView.separated(
                    itemCount: items.length,
                    separatorBuilder: (_, _) => const SizedBox(height: 8),
                    itemBuilder: (_, i) => _tarjetaTablero(items[i]),
                  ),
          ),
        ],
      ),
    );
  }

  Widget _tarjetaTablero(Map<String, dynamic> p) {
    final mensual = p['totalMensual'] as num? ?? 0;
    final unico = p['totalUnico'] as num? ?? 0;
    final vencida = _vencido(p);
    return InkWell(
      key: Key('tablero_${p['id']}'),
      borderRadius: BorderRadius.circular(12),
      onTap: () => _ver(p),
      child: Container(
        padding: const EdgeInsets.fromLTRB(12, 10, 6, 10),
        decoration: BoxDecoration(
          color: sonTarjetaAlta,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: vencida ? sonRojo : sonBorde),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Container(width: 8, height: 8, decoration: BoxDecoration(color: colorDePrioridad('${p['prioridad']}'), shape: BoxShape.circle)),
                const SizedBox(width: 8),
                Expanded(child: Tx('Nº ${p['etiqueta']}', style: TextStyle(color: sonLightGreen, fontWeight: FontWeight.bold, fontSize: 12))),
                PopupMenuButton<String>(
                  key: Key('menu_tablero_${p['id']}'),
                  tooltip: tr('Opciones'),
                  padding: EdgeInsets.zero,
                  onSelected: (accion) => _accionDeTarjeta(p, accion),
                  itemBuilder: (_) => [
                    const PopupMenuItem(value: 'editar', child: ListTile(dense: true, contentPadding: EdgeInsets.zero, leading: Icon(Icons.edit_outlined, size: 20), title: Tx('Editar'))),
                    const PopupMenuDivider(),
                    for (final e in estadosPresupuesto.where((e) => e != p['estado']))
                      PopupMenuItem(value: e, child: Tx('Pasar a ${etiquetaDeColumna(e)}')),
                    const PopupMenuDivider(),
                    PopupMenuItem(
                      value: 'eliminar',
                      child: ListTile(dense: true, contentPadding: EdgeInsets.zero, leading: Icon(Icons.delete_outline, size: 20, color: sonRojo), title: Tx('Eliminar', style: TextStyle(color: sonRojo))),
                    ),
                  ],
                  child: Icon(Icons.more_vert, size: 18, color: sonTextoSuave),
                ),
              ],
            ),
            const SizedBox(height: 6),
            Tx('${p['cliente']}', maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w600, height: 1.25)),
            const SizedBox(height: 6),
            if (mensual > 0) Tx(pesos(mensual), style: const TextStyle(fontSize: 13)),
            if (unico > 0 && mensual == 0) Tx(pesos(unico), style: const TextStyle(fontSize: 13)),
            if ('${p['responsable'] ?? ''}'.isNotEmpty)
              Padding(padding: const EdgeInsets.only(top: 4), child: Tx('${p['responsable']}', maxLines: 1, overflow: TextOverflow.ellipsis, style: TextStyle(color: sonTextoSuave, fontSize: 12))),
            if ('${p['fechaLimite'] ?? ''}'.isNotEmpty)
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Tx(vencida ? 'Venció ${fechaDia('${p['fechaLimite']}')}' : 'Hasta ${fechaDia('${p['fechaLimite']}')}', style: TextStyle(color: vencida ? sonRojo : sonTextoSuave, fontSize: 12)),
              ),
            if (p['facturado'] == true) Padding(padding: const EdgeInsets.only(top: 4), child: EtiquetaEstado(texto: 'Facturado', color: sonLightGreen)),
          ],
        ),
      ),
    );
  }

  Widget _tablero() {
    if (_cargando) return const Center(child: CircularProgressIndicator());
    if (_error != null) {
      return Center(child: Column(mainAxisSize: MainAxisSize.min, children: [Tx(_error!, style: TextStyle(color: sonRojo)), const SizedBox(height: 12), OutlinedButton.icon(onPressed: _cargar, icon: const Icon(Icons.refresh), label: const Tx('Reintentar'))]));
    }
    if (_lista.isEmpty) {
      return Center(child: Tx('Todavía no hay presupuestos. Armá el primero con "Nuevo presupuesto".', style: TextStyle(color: sonTextoSuave)));
    }
    return Column(
      children: [
        _kpis(),
        const SizedBox(height: 16),
        Expanded(
          child: LayoutBuilder(builder: (context, caja) {
            const separacion = 12.0;
            const anchoMinimo = 220.0;
            final cantidad = estadosPresupuesto.length;
            final entran = caja.maxWidth >= cantidad * anchoMinimo + (cantidad - 1) * separacion;
            if (entran) {
              final ancho = (caja.maxWidth - (cantidad - 1) * separacion) / cantidad;
              return Row(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  for (var i = 0; i < cantidad; i++) _columnaTablero(estadosPresupuesto[i], ancho: ancho, ultima: i == cantidad - 1),
                ],
              );
            }
            return Scrollbar(
              controller: _desplazamientoTablero,
              thumbVisibility: true,
              child: ListView(
                controller: _desplazamientoTablero,
                scrollDirection: Axis.horizontal,
                padding: const EdgeInsets.only(bottom: 14),
                children: [
                  for (var i = 0; i < cantidad; i++) _columnaTablero(estadosPresupuesto[i], ancho: anchoMinimo + 20, ultima: i == cantidad - 1),
                ],
              ),
            );
          }),
        ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    // Notas de técnicos y las pestañas del CRM tienen sus propios filtros: no usan la búsqueda de presupuestos.
    final enNotas = _pestanas.index >= 2;
    return Padding(
      padding: AppSpacing.pagina,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              // El encabezado común apila título y botón cuando el ancho no alcanza.
              Expanded(
                child: EncabezadoPantalla(
                  eyebrow: 'Comercial',
                  normal: 'Embudo de',
                  destacado: 'presupuestos',
                  accion: enNotas
                      ? null
                      : ElevatedButton.icon(
                          key: const Key('nuevo_presupuesto'),
                          icon: const Icon(Icons.add),
                          label: const Tx('Nuevo presupuesto'),
                          onPressed: () => _abrir(),
                        ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),
          TabBar(
            controller: _pestanas,
            isScrollable: true,
            tabAlignment: TabAlignment.start,
            tabs: const [
              Tab(text: 'Tablero'),
              Tab(text: 'Lista'),
              Tab(key: Key('tab_notas'), text: 'Notas de técnicos'),
              Tab(key: Key('tab_crm_clientes'), text: 'Clientes y contactos'),
              Tab(key: Key('tab_crm_pendientes'), text: 'Pendientes'),
              Tab(key: Key('tab_crm_conversion'), text: 'Ganados y perdidos'),
            ],
          ),
          if (!enNotas) ...[
            const SizedBox(height: 16),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                SizedBox(
                  width: 280,
                  child: TextField(
                    key: const Key('buscar_presupuesto'),
                    controller: _busqueda,
                    decoration: InputDecoration(
                      hintText: tr('Buscar por número, cliente o responsable...'),
                      prefixIcon: const Icon(Icons.search, size: 20),
                      isDense: true,
                      suffixIcon: _busqueda.text.isEmpty ? null : IconButton(icon: const Icon(Icons.close, size: 18), onPressed: _busqueda.clear),
                    ),
                  ),
                ),
                if (_pestanas.index == 1) ...[
                  PildoraFiltro(texto: 'Todos', activo: _filtro.isEmpty, alTocar: () => setState(() => _filtro = '')),
                  for (final estado in estadosPresupuesto)
                    PildoraFiltro(
                      texto: etiquetaDeColumna(estado),
                      activo: _filtro == estado,
                      color: colorEstadoPresupuesto(estado),
                      alTocar: () => setState(() => _filtro = estado),
                    ),
                ],
              ],
            ),
          ],
          const SizedBox(height: 16),
          Expanded(
            child: TabBarView(
              controller: _pestanas,
              physics: const NeverScrollableScrollPhysics(),
              children: [
                _tablero(),
                _cuerpoLista(),
                PantallaPorPresupuestar(
                  embebida: true,
                  onCambio: widget.onCambioNotas,
                  // El presupuesto recién armado aparece en el tablero: se recarga y se pasa a esa pestaña.
                  onPresupuestoArmado: () {
                    _cargar();
                    _pestanas.animateTo(0);
                  },
                ),
                const PestanaClientesCrm(),
                const PestanaPendientesCrm(),
                const PestanaConversionCrm(),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/// Detalle de un presupuesto que ya se envió: ver, PDF, seguimiento, cambiar estado, editar, eliminar o crear una versión "act".
class _DialogoPresupuesto extends StatefulWidget {
  final int id;
  final VoidCallback alCambiar;
  const _DialogoPresupuesto({required this.id, required this.alCambiar});

  @override
  State<_DialogoPresupuesto> createState() => _DialogoPresupuestoState();
}

class _DialogoPresupuestoState extends State<_DialogoPresupuesto> {
  Map<String, dynamic>? _detalle;
  String? _error;
  bool _cargando = true;
  bool _ocupado = false;
  String _prioridad = 'media';
  bool _facturado = false;
  late final TextEditingController _responsable = TextEditingController();
  late final TextEditingController _fechaLimite = TextEditingController();
  late final TextEditingController _nota = TextEditingController();
  // Del CRM: qué servicio es (para medir la conversión) y, si se perdió, por qué.
  String? _servicio;
  String? _razonPerdida;
  Map<String, dynamic> _configCrm = {};

  @override
  void initState() {
    super.initState();
    _cargar();
    ConfigCrm.leer().then((config) {
      if (mounted) setState(() => _configCrm = config);
    });
  }

  @override
  void dispose() {
    _responsable.dispose();
    _fechaLimite.dispose();
    _nota.dispose();
    super.dispose();
  }

  void _llenar(Map<String, dynamic> d) {
    _detalle = d;
    _prioridad = '${d['prioridad'] ?? 'media'}';
    if (!prioridadesPresupuesto.contains(_prioridad)) _prioridad = 'media';
    _facturado = d['facturado'] == true;
    _responsable.text = '${d['responsable'] ?? ''}';
    _fechaLimite.text = '${d['fechaLimite'] ?? ''}';
    _nota.text = '${d['notaSeguimiento'] ?? ''}';
    _servicio = d['servicio'] as String?;
    _razonPerdida = d['razonPerdida'] as String?;
  }

  Future<void> _cargar() async {
    try {
      final respuesta = await apiGet('/api/presupuestos/${widget.id}');
      if (!mounted) return;
      if (respuesta.statusCode == 200) {
        setState(() {
          _llenar(Map<String, dynamic>.from(json.decode(respuesta.body) as Map));
          _error = null;
          _cargando = false;
        });
      } else {
        setState(() { _error = mensajeError(respuesta, 'No se pudo leer el presupuesto'); _cargando = false; });
      }
    } catch (_) {
      if (mounted) setState(() { _error = mensajeSinConexion; _cargando = false; });
    }
  }

  Future<void> _estado(String estado) async {
    setState(() => _ocupado = true);
    try {
      final respuesta = await apiSend('PUT', '/api/presupuestos/${widget.id}/estado', json.encode({'estado': estado}));
      if (!mounted) return;
      if (respuesta.statusCode == 200) {
        widget.alCambiar();
        setState(() {
          _llenar(Map<String, dynamic>.from(json.decode(respuesta.body) as Map));
          _ocupado = false;
        });
      } else {
        setState(() { _error = mensajeError(respuesta, 'No se pudo cambiar el estado'); _ocupado = false; });
      }
    } catch (_) {
      if (mounted) setState(() { _error = mensajeSinConexion; _ocupado = false; });
    }
  }

  Future<void> _guardarSeguimiento() async {
    setState(() => _ocupado = true);
    try {
      final respuesta = await apiSend(
        'PUT',
        '/api/presupuestos/${widget.id}/seguimiento',
        json.encode({
          'prioridad': _prioridad,
          'responsable': _responsable.text,
          'fechaLimite': _fechaLimite.text.trim(),
          'facturado': _facturado,
          'notaSeguimiento': _nota.text,
          'servicio': _servicio ?? '',
          'razonPerdida': _razonPerdida ?? '',
        }),
      );
      if (!mounted) return;
      if (respuesta.statusCode == 200) {
        widget.alCambiar();
        setState(() {
          _llenar(Map<String, dynamic>.from(json.decode(respuesta.body) as Map));
          _ocupado = false;
        });
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Tx('Seguimiento guardado')));
      } else {
        setState(() { _error = mensajeError(respuesta, 'No se pudo guardar el seguimiento'); _ocupado = false; });
      }
    } catch (_) {
      if (mounted) setState(() { _error = mensajeSinConexion; _ocupado = false; });
    }
  }

  Future<void> _editar() async {
    final nav = Navigator.of(context);
    nav.pop();
    await nav.push<bool>(MaterialPageRoute(builder: (_) => PantallaArmarPresupuesto(presupuestoId: widget.id)));
    widget.alCambiar();
  }

  Future<void> _eliminar() async {
    final eliminado = await eliminarPresupuesto(context, id: widget.id, etiqueta: '${_detalle?['etiqueta'] ?? widget.id}');
    if (!eliminado || !mounted) return;
    widget.alCambiar();
    Navigator.pop(context);
  }

  Future<void> _actualizar({required bool repreciar}) async {
    setState(() => _ocupado = true);
    try {
      final respuesta = await apiSend('POST', '/api/presupuestos/${widget.id}/actualizar', json.encode({'repreciar': repreciar}));
      if (!mounted) return;
      if (respuesta.statusCode == 200) {
        final nuevo = Map<String, dynamic>.from(json.decode(respuesta.body) as Map);
        widget.alCambiar();
        if (!context.mounted) return;
        final nav = Navigator.of(context);
        nav.pop();
        await nav.push<bool>(
          MaterialPageRoute(builder: (_) => PantallaArmarPresupuesto(presupuestoId: (nuevo['id'] as num).toInt())),
        );
      } else {
        setState(() { _error = mensajeError(respuesta, 'No se pudo crear la versión actualizada'); _ocupado = false; });
      }
    } catch (_) {
      if (mounted) setState(() { _error = mensajeSinConexion; _ocupado = false; });
    }
  }

  /// Lista desplegable que también muestra el valor guardado aunque ya no esté en la configuración.
  Widget _desplegable(String titulo, String? valor, List<String> opciones, ValueChanged<String?> alCambiar) {
    final todas = [...opciones, if (valor != null && valor.isNotEmpty && !opciones.contains(valor)) valor];
    return DropdownButtonFormField<String?>(
      initialValue: valor != null && valor.isNotEmpty ? valor : null,
      decoration: InputDecoration(labelText: trn(titulo), isDense: true),
      items: [const DropdownMenuItem<String?>(value: null, child: Tx('—')), ...todas.map((o) => DropdownMenuItem<String?>(value: o, child: Tx(o)))],
      onChanged: _ocupado ? null : alCambiar,
    );
  }

  void _pdf() {
    abrirInforme('$apiBaseUrl/api/presupuestos/${widget.id}/pdf?token=${SesionAdmin.token}');
  }

  Future<void> _elegirFecha() async {
    final partes = _fechaLimite.text.split('-');
    final inicial = partes.length == 3 ? DateTime.tryParse(_fechaLimite.text) : DateTime.now();
    final elegida = await showDatePicker(
      context: context,
      initialDate: inicial ?? DateTime.now(),
      firstDate: DateTime(2020),
      lastDate: DateTime.now().add(const Duration(days: 800)),
    );
    if (elegida == null) return;
    _fechaLimite.text = '${elegida.year}-${elegida.month.toString().padLeft(2, '0')}-${elegida.day.toString().padLeft(2, '0')}';
    setState(() {});
  }

  @override
  Widget build(BuildContext context) {
    final d = _detalle;
    final calculo = d == null ? null : Map<String, dynamic>.from(d['calculo'] as Map? ?? {});
    return AlertDialog(
      title: Tx(d == null ? 'Presupuesto' : 'Presupuesto ${d['etiqueta']}'),
      content: SizedBox(
        width: 560,
        child: _cargando
            ? const SizedBox(height: 120, child: Center(child: CircularProgressIndicator()))
            : d == null
                ? Tx(_error ?? 'No se pudo leer')
                : SingleChildScrollView(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Wrap(spacing: 8, runSpacing: 8, children: [
                          EtiquetaEstado(texto: etiquetaDeColumna('${d['estado']}'), color: colorEstadoPresupuesto('${d['estado']}')),
                          EtiquetaEstado(texto: textoDeMargen('${calculo?['nivelMargen']}'), color: colorDeMargen('${calculo?['nivelMargen']}')),
                        ]),
                        const SizedBox(height: 12),
                        Tx('${(d['cliente'] as Map?)?['razonSocial'] ?? ''}', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                        const SizedBox(height: 8),
                        if ((calculo?['totalMensual'] as num? ?? 0) > 0) Tx('Total mensual ${pesos(calculo!['totalMensual'] as num)}', style: const TextStyle(fontSize: 15)),
                        if ((calculo?['totalUnico'] as num? ?? 0) > 0) Tx('Pago único ${pesos(calculo!['totalUnico'] as num)}'),
                        if (d['bonificacion'] != 0) Tx('Bonificación ${d['bonificacion']} %', style: TextStyle(color: sonTextoSuave)),
                        const SizedBox(height: 16),
                        Tx('SEGUIMIENTO', style: TextStyle(color: sonLightGreen, fontWeight: FontWeight.bold, fontSize: 12, letterSpacing: 1.1)),
                        const SizedBox(height: 10),
                        Row(children: [
                          Expanded(
                            child: DropdownButtonFormField<String>(
                              initialValue: _prioridad,
                              decoration: InputDecoration(labelText: tr('Prioridad'), isDense: true),
                              items: const [
                                DropdownMenuItem(value: 'baja', child: Tx('Baja')),
                                DropdownMenuItem(value: 'media', child: Tx('Media')),
                                DropdownMenuItem(value: 'alta', child: Tx('Alta')),
                              ],
                              onChanged: _ocupado ? null : (v) => setState(() => _prioridad = v ?? 'media'),
                            ),
                          ),
                          const SizedBox(width: 10),
                          Expanded(child: TextField(key: const Key('seguimiento_responsable'), controller: _responsable, enabled: !_ocupado, decoration: InputDecoration(labelText: tr('Responsable'), isDense: true))),
                        ]),
                        const SizedBox(height: 10),
                        TextField(
                          controller: _fechaLimite,
                          readOnly: true,
                          onTap: _ocupado ? null : _elegirFecha,
                          decoration: InputDecoration(
                            labelText: tr('Fecha límite'),
                            isDense: true,
                            suffixIcon: IconButton(tooltip: tr('Elegir fecha'), onPressed: _ocupado ? null : _elegirFecha, icon: const Icon(Icons.event_outlined)),
                          ),
                        ),
                        const SizedBox(height: 10),
                        _desplegable('Servicio presupuestado', _servicio, ConfigCrm.lista(_configCrm, 'servicios'), (v) => setState(() => _servicio = v)),
                        if (d['estado'] == 'Rechazado') ...[
                          const SizedBox(height: 10),
                          _desplegable('Razón de pérdida', _razonPerdida, ConfigCrm.lista(_configCrm, 'razonesPerdida'), (v) => setState(() => _razonPerdida = v)),
                        ],
                        SwitchListTile(
                          contentPadding: EdgeInsets.zero,
                          title: const Tx('Ya se facturó'),
                          value: _facturado,
                          onChanged: _ocupado ? null : (v) => setState(() => _facturado = v),
                        ),
                        TextField(controller: _nota, enabled: !_ocupado, maxLines: 2, decoration: InputDecoration(labelText: tr('Nota de seguimiento'))),
                        const SizedBox(height: 8),
                        Align(
                          alignment: Alignment.centerRight,
                          child: OutlinedButton(onPressed: _ocupado ? null : _guardarSeguimiento, child: const Tx('Guardar seguimiento')),
                        ),
                        const SizedBox(height: 8),
                        for (final item in (d['items'] as List? ?? []))
                          Padding(
                            padding: const EdgeInsets.only(bottom: 6),
                            child: Tx('· ${item['descripcion']}', style: TextStyle(color: sonTextoSuave, height: 1.3)),
                          ),
                        if ((calculo?['avisos'] as List? ?? []).isNotEmpty) ...[
                          const SizedBox(height: 8),
                          for (final aviso in (calculo!['avisos'] as List))
                            Tx('${aviso['mensaje']}', style: TextStyle(color: sonAmbar, fontSize: 13)),
                        ],
                        if (_error != null) Padding(padding: const EdgeInsets.only(top: 8), child: Tx(_error!, style: TextStyle(color: sonRojo))),
                      ],
                    ),
                  ),
      ),
      actions: [
        if (d != null)
          TextButton.icon(
            key: const Key('detalle_eliminar'),
            onPressed: _ocupado ? null : _eliminar,
            icon: Icon(Icons.delete_outline, color: sonRojo),
            label: Tx('Eliminar', style: TextStyle(color: sonRojo)),
          ),
        TextButton(onPressed: () => Navigator.pop(context), child: Tx('Cerrar', style: TextStyle(color: sonTextoSuave))),
        if (d != null) TextButton.icon(onPressed: _pdf, icon: const Icon(Icons.picture_as_pdf_outlined), label: const Tx('Ver PDF')),
        if (d != null && d['esUltimaVersion'] == true && !_ocupado)
          PopupMenuButton<String>(
            tooltip: tr('Cambiar estado'),
            onSelected: _estado,
            itemBuilder: (_) => [
              for (final e in estadosPresupuesto.where((e) => e != d['estado'] && e != 'Borrador'))
                PopupMenuItem(value: e, child: Tx(etiquetaDeColumna(e))),
            ],
            child: const Padding(padding: EdgeInsets.symmetric(horizontal: 12, vertical: 8), child: Tx('Estado')),
          ),
        if (d != null && d['esUltimaVersion'] == true)
          TextButton(
            onPressed: _ocupado ? null : () => _actualizar(repreciar: true),
            child: const Tx('Actualizar (act)'),
          ),
        if (d != null && d['editable'] == true)
          ElevatedButton.icon(
            key: const Key('detalle_editar'),
            onPressed: _ocupado ? null : _editar,
            icon: const Icon(Icons.edit_outlined, size: 18),
            label: const Tx('Editar'),
          ),
      ],
    );
  }
}
