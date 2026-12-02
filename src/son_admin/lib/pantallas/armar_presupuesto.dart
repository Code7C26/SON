import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:son_admin/config/api_config.dart';
import 'package:son_admin/pantallas/piezas.dart';
import 'package:son_admin/services/abrir_informe.dart';
import 'package:son_admin/services/api.dart';
import 'package:son_admin/services/sesion.dart';
import 'package:son_admin/theme/tema.dart';

import 'package:son_admin/i18n/idioma.dart';

/// Opciones de la planilla "Presupuestador SIMA v 3.0" (se puede escribir cualquier otra).
const List<String> formasDePagoSugeridas = [
  'Contra entrega de factura mensual',
  '100% anticipado',
  '30% anticipado y saldo contra entrega del informe',
  'A 15 días de fecha de factura',
  'A 30 días de fecha de factura',
];
const List<String> plazosSugeridos = ['A coordinar', '5 días', '10 días', '15 días', '20 días', '30 días', '40 días', '50 días', '60 días'];

/// Pantalla para armar o editar un presupuesto (borrador).
class PantallaArmarPresupuesto extends StatefulWidget {
  final int? presupuestoId;
  final List<Map<String, dynamic>>? notas;

  const PantallaArmarPresupuesto({super.key, this.presupuestoId, this.notas});

  @override
  State<PantallaArmarPresupuesto> createState() => _PantallaArmarPresupuestoState();
}

/// Un costo interno de un ítem (hora técnico, hotel, viáticos...) con su monto en pesos.
class _ParteCosto {
  final int? costoId;
  final String concepto;
  final monto = TextEditingController();

  /// Presupuestos viejos guardaban horas sin valor: se conservan tal cual hasta que se escriba un monto.
  num? cantidadVieja;

  _ParteCosto({this.costoId, this.concepto = ''});

  Map<String, dynamic>? aCuerpo() {
    final pesos = numeroDePersona(monto.text);
    if (pesos != null) return {'costoId': costoId, 'concepto': concepto, 'cantidad': 1, 'costoUnitario': pesos};
    if (cantidadVieja != null && costoId != null) return {'costoId': costoId, 'cantidad': cantidadVieja};
    return null;
  }
}

class _Linea {
  int? tarifaId;
  String? tarifaNombre;
  final List<_ParteCosto> costos = [];
  final descripcion = TextEditingController();
  final cantidad = TextEditingController(text: '1');
  final precio = TextEditingController();
  final alcance = TextEditingController();
  String periodicidad = 'mensual';
  final cuotas = TextEditingController();
  bool bonificable = true;

  void dispose() {
    descripcion.dispose();
    cantidad.dispose();
    precio.dispose();
    alcance.dispose();
    cuotas.dispose();
    for (final p in costos) {
      p.monto.dispose();
    }
  }

  Map<String, dynamic> aCuerpo() {
    final cuerpo = <String, dynamic>{
      'descripcion': descripcion.text,
      'alcance': alcance.text,
      'cantidad': numeroDePersona(cantidad.text) ?? 1,
      'periodicidad': periodicidad,
      'bonificable': bonificable,
    };
    if (tarifaId != null) cuerpo['tarifaId'] = tarifaId;
    final precioManual = numeroDePersona(precio.text);
    if (precioManual != null) cuerpo['precioManual'] = precioManual;
    if (periodicidad == 'unico') {
      final n = int.tryParse(cuotas.text.trim());
      if (n != null && n >= 2) cuerpo['prorratearMeses'] = n;
    }
    final costeo = [for (final p in costos) p.aCuerpo()].whereType<Map<String, dynamic>>().toList();
    if (costeo.isNotEmpty) cuerpo['costeo'] = costeo;
    return cuerpo;
  }
}

class _PantallaArmarPresupuestoState extends State<PantallaArmarPresupuesto> {
  final List<_Linea> _lineas = [];
  final List<int> _solicitudIds = [];
  List<Map<String, dynamic>> _clientes = [];
  List<Map<String, dynamic>> _tarifas = [];
  List<Map<String, dynamic>> _costos = [];
  int? _id;
  int? _empresaId;
  String _estado = 'Borrador';
  String? _etiqueta;
  bool _editable = true;
  bool _cargando = true;
  bool _guardando = false;
  String? _error;
  Map<String, dynamic>? _calculo;
  List<Map<String, dynamic>> _itemsCalc = [];
  Timer? _reloj;

  final _cliente = TextEditingController();
  final _atencion = TextEditingController();
  final _bonificacion = TextEditingController();
  final _observaciones = TextEditingController();
  final _referencia = TextEditingController();
  final _formaPago = TextEditingController();
  final _plazo = TextEditingController();
  final _validez = TextEditingController();
  final _focoCliente = FocusNode();
  final _focoFormaPago = FocusNode();
  final _focoPlazo = FocusNode();

  @override
  void initState() {
    super.initState();
    for (final c in [_cliente, _atencion, _bonificacion, _observaciones, _referencia, _formaPago, _plazo, _validez]) {
      c.addListener(_programarCalculo);
    }
    _preparar();
  }

  @override
  void dispose() {
    _reloj?.cancel();
    for (final c in [_cliente, _atencion, _bonificacion, _observaciones, _referencia, _formaPago, _plazo, _validez]) {
      c.dispose();
    }
    _focoCliente.dispose();
    _focoFormaPago.dispose();
    _focoPlazo.dispose();
    for (final l in _lineas) {
      l.dispose();
    }
    super.dispose();
  }

  Future<void> _preparar() async {
    try {
      await Future.wait([_cargarCatalogos(), if (widget.presupuestoId != null) _cargarPresupuesto() else Future.value()]);
      if (widget.presupuestoId == null) _cargarNotas();
      if (_lineas.isEmpty) _agregarLinea();
      if (!mounted) return;
      setState(() => _cargando = false);
      _calcular();
    } catch (_) {
      if (mounted) setState(() { _error = mensajeSinConexion; _cargando = false; });
    }
  }

  Future<void> _cargarCatalogos() async {
    final respuestas = await Future.wait([apiGet('/api/clientes'), apiGet('/api/tarifas'), apiGet('/api/costos'), apiGet('/api/comercial/config')]);
    if (respuestas[0].statusCode == 200) {
      _clientes = (json.decode(respuestas[0].body) as List).map((c) => Map<String, dynamic>.from(c as Map)).toList();
    }
    if (respuestas[1].statusCode == 200) {
      final datos = json.decode(respuestas[1].body) as Map;
      _tarifas = (datos['tarifas'] as List).map((t) => Map<String, dynamic>.from(t as Map)).where((t) => t['activa'] != false).toList();
    }
    if (respuestas[2].statusCode == 200) {
      final datos = json.decode(respuestas[2].body) as Map;
      _costos = (datos['costos'] as List).map((c) => Map<String, dynamic>.from(c as Map)).toList();
    }
    if (respuestas[3].statusCode == 200 && widget.presupuestoId == null) {
      final config = json.decode(respuestas[3].body) as Map;
      final textos = Map<String, dynamic>.from(config['textos'] as Map? ?? {});
      _formaPago.text = '${textos['forma_pago'] ?? ''}';
      _plazo.text = '${textos['plazo_entrega'] ?? ''}';
      _validez.text = '${textos['validez'] ?? ''}';
      if (_observaciones.text.trim().isEmpty) _observaciones.text = '${textos['observaciones'] ?? ''}';
    }
  }

  /// Campo de texto libre que ofrece las opciones de la planilla al tocarlo.
  Widget _campoConSugerencias({required TextEditingController controlador, required FocusNode foco, required String etiqueta, required List<String> opciones, Key? clave}) {
    return LayoutBuilder(
      builder: (context, restricciones) => RawAutocomplete<String>(
        textEditingController: controlador,
        focusNode: foco,
        optionsBuilder: (valor) {
          final buscado = sinAcentos(valor.text);
          final coinciden = opciones.where((o) => sinAcentos(o).contains(buscado)).toList();
          return coinciden.isEmpty || opciones.contains(valor.text) ? opciones : coinciden;
        },
        fieldViewBuilder: (context, c, f, alEnviar) => TextField(
          key: clave,
          controller: c,
          focusNode: f,
          enabled: _editable,
          decoration: InputDecoration(labelText: tr(etiqueta), suffixIcon: _editable ? const Icon(Icons.arrow_drop_down) : null),
        ),
        optionsViewBuilder: (context, alElegir, lista) => Align(
          alignment: Alignment.topLeft,
          child: Material(
            elevation: 4,
            borderRadius: BorderRadius.circular(16),
            child: ConstrainedBox(
              constraints: BoxConstraints(maxHeight: 240, maxWidth: restricciones.maxWidth),
              child: ListView(
                padding: EdgeInsets.zero,
                shrinkWrap: true,
                children: [for (final opcion in lista) ListTile(dense: true, title: Tx(opcion), onTap: () => alElegir(opcion))],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Future<void> _cargarPresupuesto() async {
    final respuesta = await apiGet('/api/presupuestos/${widget.presupuestoId}');
    if (respuesta.statusCode != 200) {
      _error = mensajeError(respuesta, 'No se pudo abrir el presupuesto');
      return;
    }
    final d = json.decode(respuesta.body) as Map;
    _id = (d['id'] as num).toInt();
    _etiqueta = '${d['etiqueta']}';
    _estado = '${d['estado']}';
    _editable = d['editable'] == true;
    _empresaId = (d['empresaId'] as num?)?.toInt();
    final cliente = Map<String, dynamic>.from(d['cliente'] as Map? ?? {});
    _cliente.text = '${cliente['razonSocial'] ?? ''}';
    _atencion.text = '${cliente['atencion'] ?? ''}';
    _bonificacion.text = d['bonificacion'] == 0 || d['bonificacion'] == null ? '' : '${d['bonificacion']}';
    _observaciones.text = '${d['observaciones'] ?? ''}';
    _referencia.text = '${d['referencia'] ?? ''}';
    _formaPago.text = '${d['formaPago'] ?? ''}';
    _plazo.text = '${d['plazoEntrega'] ?? ''}';
    _validez.text = '${d['validez'] ?? ''}';
    _solicitudIds.addAll(((d['solicitudIds'] as List?) ?? []).map((x) => (x as num).toInt()));
    for (final item in (d['items'] as List? ?? [])) {
      final mapa = Map<String, dynamic>.from(item as Map);
      final linea = _Linea();
      linea.tarifaId = (mapa['tarifaId'] as num?)?.toInt();
      linea.descripcion.text = '${mapa['descripcion'] ?? ''}';
      linea.alcance.text = '${mapa['alcance'] ?? ''}';
      linea.cantidad.text = '${mapa['cantidad'] ?? 1}';
      if (mapa['precioOrigen'] == 'manual') linea.precio.text = '${(mapa['precioUnitario'] as num?)?.round() ?? ''}';
      linea.periodicidad = '${mapa['periodicidad'] ?? 'mensual'}';
      if (mapa['prorratearMeses'] != null) linea.cuotas.text = '${mapa['prorratearMeses']}';
      linea.bonificable = mapa['bonificable'] != false;
      for (final p in (mapa['costeo'] as List? ?? [])) {
        final parte = Map<String, dynamic>.from(p as Map);
        final costo = _ParteCosto(costoId: (parte['costoId'] as num?)?.toInt(), concepto: '${parte['concepto'] ?? ''}');
        final cant = parte['cantidad'] as num?;
        final unitario = parte['costoUnitario'] as num?;
        if (unitario != null) {
          costo.monto.text = '${((cant ?? 1) * unitario).round()}';
        } else {
          costo.cantidadVieja = cant;
        }
        linea.costos.add(costo);
      }
      _escuchar(linea);
      _lineas.add(linea);
    }
  }

  void _cargarNotas() {
    final notas = widget.notas ?? [];
    if (notas.isEmpty) return;
    _empresaId = (notas.first['empresa_id'] as num?)?.toInt();
    _cliente.text = '${notas.first['empresa'] ?? ''}';
    for (final nota in notas) {
      _solicitudIds.add((nota['id'] as num).toInt());
      final linea = _Linea();
      linea.descripcion.text = '${nota['descripcion'] ?? ''}';
      linea.cantidad.text = '${nota['cantidad'] ?? 1}';
      linea.periodicidad = 'unico';
      linea.bonificable = false;
      _escuchar(linea);
      _lineas.add(linea);
    }
  }

  void _escuchar(_Linea linea) {
    for (final c in [linea.descripcion, linea.cantidad, linea.precio, linea.alcance, linea.cuotas, for (final p in linea.costos) p.monto]) {
      c.addListener(_programarCalculo);
    }
  }

  void _agregarCosto(_Linea linea, Map<String, dynamic> costo) {
    final parte = _ParteCosto(costoId: (costo['id'] as num).toInt(), concepto: '${costo['concepto']}');
    parte.monto.addListener(_programarCalculo);
    setState(() => linea.costos.add(parte));
  }

  void _sacarCosto(_Linea linea, _ParteCosto parte) {
    setState(() => linea.costos.remove(parte));
    // El campo todavía está en pantalla hasta el próximo cuadro: se libera después.
    WidgetsBinding.instance.addPostFrameCallback((_) => parte.monto.dispose());
    _programarCalculo();
  }

  String _nombreDeCosto(_ParteCosto parte) {
    if (parte.concepto.isNotEmpty) return parte.concepto;
    for (final c in _costos) {
      if ((c['id'] as num).toInt() == parte.costoId) return '${c['concepto']}';
    }
    return tr('Costo');
  }

  void _agregarLinea() {
    final linea = _Linea();
    _escuchar(linea);
    setState(() => _lineas.add(linea));
    _programarCalculo();
  }

  void _sacarLinea(int i) {
    setState(() {
      _lineas.removeAt(i).dispose();
    });
    _programarCalculo();
  }

  void _programarCalculo() {
    _reloj?.cancel();
    _reloj = Timer(const Duration(milliseconds: 400), _calcular);
  }

  Map<String, dynamic> _cuerpo() {
    Map<String, dynamic>? clienteElegido;
    for (final c in _clientes) {
      if ('${c['razon_social']}'.toLowerCase() == _cliente.text.trim().toLowerCase()) {
        clienteElegido = c;
        break;
      }
    }
    return {
      if ((_empresaId ?? (clienteElegido?['id'] as num?)?.toInt()) != null) 'empresaId': _empresaId ?? (clienteElegido!['id'] as num).toInt(),
      'cliente': {
        'razonSocial': _cliente.text,
        'atencion': _atencion.text,
      },
      'bonificacion': numeroDePersona(_bonificacion.text) ?? 0,
      'observaciones': _observaciones.text,
      'referencia': _referencia.text,
      'formaPago': _formaPago.text,
      'plazoEntrega': _plazo.text,
      'validez': _validez.text,
      'items': [for (final l in _lineas) l.aCuerpo()],
      'solicitudIds': _solicitudIds,
    };
  }

  Future<void> _calcular() async {
    if (!mounted) return;
    try {
      final respuesta = await apiSend('POST', '/api/presupuestos/calcular', json.encode(_cuerpo()));
      if (!mounted) return;
      if (respuesta.statusCode == 200) {
        final datos = json.decode(respuesta.body) as Map;
        setState(() {
          _calculo = Map<String, dynamic>.from(datos['calculo'] as Map);
          _itemsCalc = (datos['items'] as List? ?? []).map((i) => Map<String, dynamic>.from(i as Map)).toList();
        });
      }
    } catch (_) {}
  }

  Future<void> _elegirTarifa(_Linea linea) async {
    final elegida = await showDialog<Map<String, dynamic>>(
      context: context,
      builder: (_) => _DialogoElegirTarifa(tarifas: _tarifas),
    );
    if (elegida == null || !mounted) return;
    setState(() {
      linea.tarifaId = (elegida['id'] as num).toInt();
      linea.tarifaNombre = [elegida['familia'], elegida['servicio'], elegida['tramo']].where((x) => '$x'.trim().isNotEmpty).join(' · ');
      if (linea.descripcion.text.trim().isEmpty) {
        linea.descripcion.text = [elegida['servicio'], elegida['tramo']].where((x) => '$x'.trim().isNotEmpty).join(' — ');
      }
      if ('${elegida['alcance'] ?? ''}'.trim().isNotEmpty && linea.alcance.text.trim().isEmpty) {
        linea.alcance.text = '${elegida['alcance']}';
      }
      linea.precio.clear();
    });
    _programarCalculo();
  }

  Future<bool> _guardar({bool enviar = false}) async {
    if (_guardando) return false;
    setState(() { _error = null; _guardando = true; });
    try {
      final cuerpo = json.encode(_cuerpo());
      final respuesta = _id == null
          ? await apiSend('POST', '/api/presupuestos', cuerpo)
          : await apiSend('PUT', '/api/presupuestos/$_id', cuerpo);
      if (!mounted) return false;
      if (respuesta.statusCode != 200) {
        setState(() { _error = mensajeError(respuesta, 'No se pudo guardar'); _guardando = false; });
        return false;
      }
      final detalle = Map<String, dynamic>.from(json.decode(respuesta.body) as Map);
      _id = (detalle['id'] as num).toInt();
      _etiqueta = '${detalle['etiqueta']}';
      if (enviar) {
        final envio = await apiSend('PUT', '/api/presupuestos/$_id/estado', json.encode({'estado': 'Enviado'}));
        if (!mounted) return false;
        if (envio.statusCode != 200) {
          setState(() { _error = mensajeError(envio, 'Se guardó, pero no se pudo marcar como enviado'); _guardando = false; });
          return false;
        }
        _estado = 'Enviado';
      }
      setState(() => _guardando = false);
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Tx(enviar ? 'Presupuesto ${_etiqueta ?? ''} marcado como enviado' : (_estado == 'Borrador' ? 'Borrador guardado' : 'Cambios guardados'))));
      return true;
    } catch (_) {
      if (mounted) setState(() { _error = mensajeSinConexion; _guardando = false; });
      return false;
    }
  }

  Future<void> _borrar() async {
    if (_id == null) {
      Navigator.pop(context, false);
      return;
    }
    final eliminado = await eliminarPresupuesto(context, id: _id!, etiqueta: _etiqueta ?? '$_id');
    if (eliminado && mounted) Navigator.pop(context, true);
  }

  Widget _lineaWidget(_Linea linea, int i) {
    final calc = i < _itemsCalc.length ? _itemsCalc[i] : null;
    final lineaCalc = i < ((_calculo?['lineas'] as List?)?.length ?? 0) ? Map<String, dynamic>.from((_calculo!['lineas'] as List)[i] as Map) : null;
    final precioTarifa = calc?['precioTarifa'];
    return Container(
      key: Key('linea_$i'),
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(14),
      decoration: decoracionTarjeta(),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              CircleAvatar(radius: 12, backgroundColor: sonTarjetaAlta, child: Tx('${i + 1}', style: TextStyle(fontSize: 12, color: sonLightGreen))),
              const SizedBox(width: 10),
              Expanded(
                child: Tx(
                  linea.tarifaNombre ?? (linea.tarifaId == null ? 'Ítem suelto' : 'Del tarifario'),
                  style: TextStyle(color: sonTextoSuave, fontSize: 12.5),
                ),
              ),
              if (_editable) ...[
                TextButton(onPressed: () => _elegirTarifa(linea), child: const Tx('Del tarifario')),
                IconButton(tooltip: tr('Sacar ítem'), onPressed: _lineas.length == 1 ? null : () => _sacarLinea(i), icon: Icon(Icons.close, size: 18, color: sonTextoSuave)),
              ],
            ],
          ),
          const SizedBox(height: 8),
          TextField(controller: linea.descripcion, enabled: _editable, maxLines: 2, decoration: InputDecoration(labelText: tr('Descripción'))),
          const SizedBox(height: 8),
          Row(
            children: [
              SizedBox(width: 90, child: TextField(controller: linea.cantidad, enabled: _editable, decoration: InputDecoration(labelText: tr('Cant.')))),
              const SizedBox(width: 10),
              Expanded(
                child: TextField(
                  controller: linea.precio,
                  enabled: _editable,
                  decoration: InputDecoration(
                    labelText: tr('Precio a mano (opcional)'),
                    hintText: precioTarifa == null ? null : tr('Tarifa: ${pesos(precioTarifa as num)}'),
                  ),
                ),
              ),
              const SizedBox(width: 10),
              SizedBox(
                width: 160,
                child: DropdownButtonFormField<String>(
                  initialValue: linea.periodicidad,
                  isExpanded: true,
                  decoration: InputDecoration(labelText: tr('Cómo se cobra')),
                  items: const [
                    DropdownMenuItem(value: 'mensual', child: Tx('Por mes')),
                    DropdownMenuItem(value: 'unico', child: Tx('Pago único')),
                  ],
                  onChanged: !_editable ? null : (v) {
                    setState(() => linea.periodicidad = v ?? 'mensual');
                    _programarCalculo();
                  },
                ),
              ),
            ],
          ),
          if (linea.periodicidad == 'unico') ...[
            const SizedBox(height: 8),
            SizedBox(width: 220, child: TextField(controller: linea.cuotas, enabled: _editable, decoration: InputDecoration(labelText: tr('Prorratear en N meses (vacío = no)')))),
          ],
          const SizedBox(height: 4),
          Row(
            children: [
              FilterChip(
                label: const Tx('Aplica bonificación'),
                selected: linea.bonificable,
                onSelected: !_editable ? null : (v) {
                  setState(() => linea.bonificable = v);
                  _programarCalculo();
                },
              ),
              const Spacer(),
              if (lineaCalc != null)
                Tx(pesos(lineaCalc['neto'] as num?), style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
            ],
          ),
          const SizedBox(height: 10),
          Wrap(
            spacing: 10,
            runSpacing: 10,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              for (final parte in linea.costos)
                SizedBox(
                  key: ObjectKey(parte),
                  width: 210,
                  child: TextField(
                    controller: parte.monto,
                    enabled: _editable,
                    keyboardType: const TextInputType.numberWithOptions(decimal: true),
                    decoration: InputDecoration(
                      labelText: _nombreDeCosto(parte),
                      prefixText: '\$ ',
                      hintText: parte.cantidadVieja == null ? null : tr('${parte.cantidadVieja} u. (tabla)'),
                      isDense: true,
                      suffixIcon: !_editable
                          ? null
                          : IconButton(tooltip: tr('Sacar costo'), icon: Icon(Icons.close, size: 16, color: sonTextoSuave), onPressed: () => _sacarCosto(linea, parte)),
                    ),
                  ),
                ),
              if (_editable)
                Builder(builder: (context) {
                  final elegidos = {for (final p in linea.costos) p.costoId};
                  final libres = _costos.where((c) => !elegidos.contains((c['id'] as num).toInt())).toList();
                  return PopupMenuButton<Map<String, dynamic>>(
                    tooltip: tr('Agregar costo'),
                    enabled: libres.isNotEmpty,
                    onSelected: (c) => _agregarCosto(linea, c),
                    itemBuilder: (context) => [for (final c in libres) PopupMenuItem(value: c, child: Tx('${c['concepto']}'))],
                    child: const Chip(
                      avatar: Icon(Icons.add, size: 18),
                      label: Tx('Costo interno'),
                      shape: StadiumBorder(),
                    ),
                  );
                }),
            ],
          ),
        ],
      ),
    );
  }

  Widget _resumen() {
    final c = _calculo;
    final avisos = (c?['avisos'] as List? ?? []).map((a) => Map<String, dynamic>.from(a as Map)).toList();
    return Container(
      width: 320,
      padding: const EdgeInsets.all(18),
      decoration: decoracionTarjeta(),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Tx('Cuentas', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
          const SizedBox(height: 14),
          _filaResumen('Mensual', pesos(c?['totalMensual'] as num?)),
          _filaResumen('Pago único', pesos(c?['totalUnico'] as num?)),
          if ((c?['descuentoTotal'] as num? ?? 0) > 0) _filaResumen('Descuento', pesos(c!['descuentoTotal'] as num)),
          const Divider(height: 24),
          _filaResumen('IVA mensual', pesos(c?['ivaMensual'] as num?)),
          _filaResumen('IVA pago único', pesos(c?['ivaUnico'] as num?)),
          const SizedBox(height: 8),
          EtiquetaEstado(texto: textoDeMargen('${c?['nivelMargen']}'), color: colorDeMargen('${c?['nivelMargen']}')),
          if (c?['margen'] != null) Padding(padding: const EdgeInsets.only(top: 6), child: Tx('Margen ${c!['margen']} %', style: TextStyle(color: sonTextoSuave, fontSize: 13))),
          if (avisos.isNotEmpty) ...[
            const SizedBox(height: 16),
            for (final aviso in avisos)
              Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: Tx('${aviso['mensaje']}', style: TextStyle(color: sonAmbar, fontSize: 12.5, height: 1.3)),
              ),
          ],
        ],
      ),
    );
  }

  Widget _filaResumen(String rotulo, String valor) => Padding(
        padding: const EdgeInsets.only(bottom: 8),
        child: Row(children: [Expanded(child: Tx(rotulo, style: TextStyle(color: sonTextoSuave))), Tx(valor, style: const TextStyle(fontWeight: FontWeight.w600))]),
      );

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: sonFondo,
      appBar: AppBar(
        title: Tx(_etiqueta == null ? 'Nuevo presupuesto' : 'Presupuesto $_etiqueta'),
        leading: IconButton(
          tooltip: tr('Volver'),
          icon: const Icon(Icons.arrow_back),
          onPressed: () => Navigator.pop(context, _id != null),
        ),
        actions: [
          if (_id != null) TextButton.icon(onPressed: () => abrirInforme('$apiBaseUrl/api/presupuestos/$_id/pdf?token=${SesionAdmin.token}'), icon: const Icon(Icons.picture_as_pdf_outlined), label: const Tx('PDF')),
          if (_id != null)
            TextButton.icon(
              key: const Key('eliminar_presupuesto'),
              onPressed: _guardando ? null : _borrar,
              icon: Icon(Icons.delete_outline, color: sonRojo),
              label: Tx('Eliminar', style: TextStyle(color: sonRojo)),
            ),
          // Uno ya enviado (o aceptado, rechazado...) se corrige sin cambiarle el estado.
          if (_editable && _estado != 'Borrador')
            Padding(
              padding: const EdgeInsets.only(right: 12),
              child: ElevatedButton(
                key: const Key('guardar_cambios'),
                onPressed: _guardando ? null : () async { if (await _guardar() && context.mounted) Navigator.pop(context, true); },
                child: const Tx('Guardar cambios'),
              ),
            ),
          if (_editable && _estado == 'Borrador') TextButton(onPressed: _guardando ? null : () async { if (await _guardar() && context.mounted) Navigator.pop(context, true); }, child: const Tx('Guardar borrador')),
          if (_editable && _estado == 'Borrador')
            Padding(
              padding: const EdgeInsets.only(right: 12),
              child: ElevatedButton(
                key: const Key('enviar_presupuesto'),
                onPressed: _guardando ? null : () async { if (await _guardar(enviar: true) && context.mounted) Navigator.pop(context, true); },
                child: const Tx('Marcar como enviado'),
              ),
            ),
        ],
      ),
      body: _cargando
          ? const Center(child: CircularProgressIndicator())
          : Padding(
              padding: const EdgeInsets.fromLTRB(28, 18, 28, 24),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    child: ListView(
                      children: [
                        if (_error != null) Padding(padding: const EdgeInsets.only(bottom: 12), child: Tx(_error!, style: TextStyle(color: sonRojo, fontWeight: FontWeight.w600))),
                        if (!_editable) Padding(padding: const EdgeInsets.only(bottom: 12), child: EtiquetaEstado(texto: 'Versión anterior: solo lectura', color: sonAzul)),
                        Wrap(
                          spacing: 12,
                          runSpacing: 12,
                          children: [
                            SizedBox(
                              width: 360,
                              child: RawAutocomplete<Map<String, dynamic>>(
                                textEditingController: _cliente,
                                focusNode: _focoCliente,
                                displayStringForOption: (c) => '${c['razon_social']}',
                                optionsBuilder: (valor) {
                                  final buscado = sinAcentos(valor.text);
                                  if (buscado.isEmpty) return _clientes;
                                  return _clientes.where((c) => sinAcentos('${c['razon_social']}').contains(buscado));
                                },
                                onSelected: (c) {
                                  _empresaId = (c['id'] as num).toInt();
                                  _cliente.text = '${c['razon_social']}';
                                  if (_atencion.text.isEmpty) _atencion.text = '${c['contacto'] ?? ''}';
                                  _programarCalculo();
                                },
                                fieldViewBuilder: (context, controlador, foco, alEnviar) => TextField(
                                  key: const Key('cliente_presupuesto'),
                                  controller: controlador,
                                  focusNode: foco,
                                  enabled: _editable,
                                  decoration: InputDecoration(labelText: tr('Cliente *'), hintText: tr('Elegí de la lista o escribí el nombre')),
                                ),
                                optionsViewBuilder: (context, alElegir, opciones) => Align(
                                  alignment: Alignment.topLeft,
                                  child: Material(
                                    elevation: 4,
                                    borderRadius: BorderRadius.circular(8),
                                    child: ConstrainedBox(
                                      constraints: const BoxConstraints(maxHeight: 240, maxWidth: 360),
                                      child: ListView(padding: EdgeInsets.zero, shrinkWrap: true, children: [
                                        for (final c in opciones) ListTile(dense: true, title: Tx('${c['razon_social']}'), onTap: () => alElegir(c)),
                                      ]),
                                    ),
                                  ),
                                ),
                              ),
                            ),
                            SizedBox(width: 220, child: TextField(controller: _atencion, enabled: _editable, decoration: InputDecoration(labelText: tr('Atención')))),
                            SizedBox(width: 140, child: TextField(controller: _bonificacion, enabled: _editable, decoration: InputDecoration(labelText: tr('Bonificación %')))),
                          ],
                        ),
                        const SizedBox(height: 18),
                        for (var i = 0; i < _lineas.length; i++) _lineaWidget(_lineas[i], i),
                        if (_editable)
                          OutlinedButton.icon(key: const Key('agregar_item'), onPressed: _agregarLinea, icon: const Icon(Icons.add), label: const Tx('Agregar ítem')),
                        const SizedBox(height: 16),
                        TextField(controller: _observaciones, enabled: _editable, maxLines: 3, decoration: InputDecoration(labelText: tr('Observaciones'))),
                        const SizedBox(height: 10),
                        TextField(controller: _referencia, enabled: _editable, decoration: InputDecoration(labelText: tr('Valor de referencia (cómo se actualiza el precio)'))),
                        const SizedBox(height: 10),
                        Row(children: [
                          Expanded(child: _campoConSugerencias(controlador: _formaPago, foco: _focoFormaPago, etiqueta: 'Forma de pago', opciones: formasDePagoSugeridas, clave: const Key('campo_forma_pago'))),
                          const SizedBox(width: 10),
                          Expanded(child: _campoConSugerencias(controlador: _plazo, foco: _focoPlazo, etiqueta: 'Plazo de entrega', opciones: plazosSugeridos, clave: const Key('campo_plazo'))),
                        ]),
                        const SizedBox(height: 10),
                        TextField(controller: _validez, enabled: _editable, maxLines: 2, decoration: InputDecoration(labelText: tr('Validez de la oferta'))),
                      ],
                    ),
                  ),
                  const SizedBox(width: 18),
                  _resumen(),
                ],
              ),
            ),
    );
  }
}

/// Abre el armado de un presupuesto, opcionalmente con notas de técnicos ya elegidas.
Future<bool> armarPresupuesto(BuildContext context, {int? id, List<Map<String, dynamic>>? notas}) async {
  final cambiado = await Navigator.of(context).push<bool>(
    MaterialPageRoute(builder: (_) => PantallaArmarPresupuesto(presupuestoId: id, notas: notas)),
  );
  return cambiado == true;
}

/// Pide confirmación y elimina un presupuesto, en cualquier estado. Devuelve true si se eliminó.
Future<bool> eliminarPresupuesto(BuildContext context, {required int id, required String etiqueta}) async {
  final ok = await showDialog<bool>(
    context: context,
    builder: (contexto) => AlertDialog(
      title: const Tx('Eliminar presupuesto'),
      content: Tx('¿Eliminar el presupuesto Nº $etiqueta? No se puede deshacer.'),
      actions: [
        TextButton(onPressed: () => Navigator.pop(contexto, false), child: const Tx('Cancelar')),
        ElevatedButton(
          key: const Key('confirmar_eliminar_presupuesto'),
          style: ElevatedButton.styleFrom(backgroundColor: sonRojo, foregroundColor: Colors.white),
          onPressed: () => Navigator.pop(contexto, true),
          child: const Tx('Eliminar'),
        ),
      ],
    ),
  );
  if (ok != true || !context.mounted) return false;
  try {
    final respuesta = await apiSend('DELETE', '/api/presupuestos/$id');
    if (!context.mounted) return false;
    if (respuesta.statusCode == 200) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Tx('Presupuesto Nº $etiqueta eliminado')));
      return true;
    }
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Tx(mensajeError(respuesta, 'No se pudo eliminar'))));
  } catch (_) {
    if (context.mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Tx(mensajeSinConexion)));
  }
  return false;
}

class _DialogoElegirTarifa extends StatefulWidget {
  final List<Map<String, dynamic>> tarifas;
  const _DialogoElegirTarifa({required this.tarifas});

  @override
  State<_DialogoElegirTarifa> createState() => _DialogoElegirTarifaState();
}

class _DialogoElegirTarifaState extends State<_DialogoElegirTarifa> {
  final _busqueda = TextEditingController();

  @override
  void dispose() {
    _busqueda.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final visibles = widget.tarifas.where((t) {
      final texto = '${t['familia']} ${t['servicio']} ${t['tramo']} ${t['detalle'] ?? ''}';
      return coincideBusqueda(texto, _busqueda.text);
    }).toList();
    return AlertDialog(
      title: const Tx('Elegir del tarifario'),
      content: SizedBox(
        width: 560,
        height: 460,
        child: Column(
          children: [
            TextField(controller: _busqueda, onChanged: (_) => setState(() {}), decoration: InputDecoration(prefixIcon: Icon(Icons.search), hintText: tr('Buscar...'))),
            const SizedBox(height: 12),
            Expanded(
              child: ListView.builder(
                itemCount: visibles.length,
                itemBuilder: (_, i) {
                  final t = visibles[i];
                  final sinValor = t['valorActual'] == null;
                  return ListTile(
                    title: Tx('${t['servicio']}'),
                    subtitle: Tx([t['familia'], t['tramo']].where((x) => '$x'.trim().isNotEmpty).join(' · ')),
                    trailing: Tx(sinValor ? 'Sin valor' : pesos(t['valorActual'] as num?), style: TextStyle(color: sinValor ? sonAmbar : sonTexto, fontWeight: FontWeight.bold)),
                    onTap: () => Navigator.pop(context, t),
                  );
                },
              ),
            ),
          ],
        ),
      ),
      actions: [TextButton(onPressed: () => Navigator.pop(context), child: const Tx('Cancelar'))],
    );
  }
}
