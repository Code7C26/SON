import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:son_tecnico/pantallas/operacion.dart';
import 'package:son_tecnico/theme/tema.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  Future<void> abrir(WidgetTester tester, void Function(List<Map<String, dynamic>>) alCerrar) async {
    tester.view.physicalSize = const Size(1080, 4000);
    tester.view.devicePixelRatio = 2;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(MaterialApp(
      theme: temaSon(),
      home: Builder(
        builder: (context) => Scaffold(
          body: Center(
            child: ElevatedButton(
              onPressed: () async => alCerrar(await pedirGastos(context, orden: const {'id': 7, 'cliente': 'Acerbon'})),
              child: const Text('abrir'),
            ),
          ),
        ),
      ),
    ));
    await tester.tap(find.text('abrir'));
    await tester.pumpAndSettle();
  }

  testWidgets('se cargan varios gastos de la visita en una sola ventana', (tester) async {
    List<Map<String, dynamic>>? resultado;
    await abrir(tester, (gastos) => resultado = gastos);

    await tester.enterText(find.byKey(const Key('gasto_km_inicio')), '1000');
    await tester.enterText(find.byKey(const Key('gasto_km_fin')), '1080');
    await tester.enterText(find.byKey(const Key('gasto_monto_0')), '50.000');
    await tester.tap(find.byKey(const Key('gasto_agregar')));
    await tester.pump();
    await tester.enterText(find.byKey(const Key('gasto_monto_1')), '3500,50');
    await tester.tap(find.byKey(const Key('gasto_agregar')));
    await tester.pump();
    expect(find.text('Guardar 3 gastos'), findsOneWidget);

    // El tercero queda vacío: no se guarda.
    await tester.tap(find.byKey(const Key('gasto_guardar')));
    await tester.pumpAndSettle();

    expect(resultado, hasLength(2));
    final primero = resultado![0];
    final segundo = resultado![1];
    expect(primero['tipo'], 'Combustible');
    expect(primero['monto'], '50000');
    expect(primero['kmInicio'], 1000);
    expect(primero['kmFin'], 1080);
    expect(primero['ordenId'], 7);
    expect(segundo['tipo'], 'Peaje', reason: 'el segundo arranca en un tipo distinto');
    expect(segundo['monto'], '3500.50');
    expect(segundo['kmInicio'], isNull, reason: 'el kilometraje va una sola vez');
    expect(segundo['kmFin'], isNull);
    expect(primero['idCliente'], isNot(segundo['idCliente']));
  });

  testWidgets('se puede quitar un gasto antes de guardar', (tester) async {
    List<Map<String, dynamic>>? resultado;
    await abrir(tester, (gastos) => resultado = gastos);

    await tester.enterText(find.byKey(const Key('gasto_monto_0')), '100');
    await tester.tap(find.byKey(const Key('gasto_agregar')));
    await tester.pump();
    await tester.enterText(find.byKey(const Key('gasto_monto_1')), '200');
    await tester.tap(find.byTooltip('Quitar').first);
    await tester.pump();
    expect(find.byKey(const Key('gasto_monto_1')), findsNothing);

    await tester.tap(find.byKey(const Key('gasto_guardar')));
    await tester.pumpAndSettle();
    expect(resultado, hasLength(1));
    expect(resultado!.single['monto'], '200');
  });

  testWidgets('sin monto, foto ni kilometraje no deja guardar', (tester) async {
    List<Map<String, dynamic>>? resultado;
    await abrir(tester, (gastos) => resultado = gastos);

    await tester.tap(find.byKey(const Key('gasto_guardar')));
    await tester.pumpAndSettle();
    expect(resultado, isNull);
    expect(find.text('Cargá el monto, el kilometraje o una foto'), findsOneWidget);
  });
}
