import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sahayak_app/roles/admin_dashboard.dart';
import 'package:sahayak_app/roles/asha_extras.dart';
import 'package:sahayak_app/roles/patient_dashboard.dart';
import 'package:sahayak_app/roles/role_gate.dart';
import 'package:sahayak_app/shared_store/shared_store.dart';
import 'helpers.dart';

Widget host(Widget child) => MaterialApp(home: Scaffold(body: child));

String textOf(WidgetTester t, Key k) => (t.widget(find.byKey(k)) as Text).data!;

void main() {
  testWidgets('role selector shows the three roles and opens Patient / Admin, each with Switch role', (t) async {
    t.view.physicalSize = const Size(900, 2400);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    final s = await makeStore();
    SharedStore.instance = s;
    await t.pumpWidget(MaterialApp(home: RoleGate(ashaBuilder: (sw) => Scaffold(body: TextButton(onPressed: sw, child: const Text('ASHA APP'))))));
    expect(find.text('Patient'), findsOneWidget);
    expect(find.text('ASHA Worker'), findsOneWidget);
    expect(find.text('Admin'), findsOneWidget);
    await t.tap(find.text('ASHA Worker'));
    await t.pump();
    expect(find.text('ASHA APP'), findsOneWidget);
    await t.tap(find.text('ASHA APP')); // its switch-role action
    await t.pump();
    await t.tap(find.text('Admin'));
    await t.pump();
    expect(find.text('Switch role'), findsOneWidget);
    await t.tap(find.text('Switch role'));
    await t.pump();
    await t.tap(find.text('Patient'));
    await t.pump();
    expect(find.text('Switch role'), findsOneWidget);
  });

  testWidgets('a)+b)+c) Patient, ASHA and Admin screens on ONE store update each other live', (t) async {
    t.view.physicalSize = const Size(1200, 3600);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    final s = await makeStore();
    await t.pumpWidget(MaterialApp(
      home: Scaffold(
        body: Row(children: [
          Expanded(child: PatientDashboard(onSwitchRole: () {}, store: s)),
          Expanded(child: AshaExtras(ashaId: 'A1', store: s)),
          Expanded(child: AdminDashboard(onSwitchRole: () {}, store: s)),
        ]),
      ),
    ));
    expect(textOf(t, const Key('pending-A1')), 'Pending 2');

    // a) patient requests a visit
    await t.tap(find.byKey(const Key('btn-request-visit')));
    await t.pump();
    expect(textOf(t, const Key('pending-A1')), 'Pending 3'); // Admin
    expect(textOf(t, const Key('open-A1')), 'Open requests 1');
    expect(find.text('Requested by patient'), findsWidgets); // ASHA list
    expect(find.text('Requested, waiting'), findsWidgets); // patient

    // c) patient says visited before the ASHA marked it -> mismatch on Admin
    await t.tap(find.byKey(const Key('btn-report-visited')));
    await t.pump();
    expect(find.textContaining('Patient says visited, ASHA has not marked'), findsWidgets);
    expect(textOf(t, const Key('mismatch-A1')), 'Mismatch 1');

    // b) ASHA marks it visited from her list
    await t.tap(find.text('Mark visited'));
    await t.pump();
    expect(textOf(t, const Key('pending-A1')), 'Pending 2');
    expect(textOf(t, const Key('visited-A1')), 'Visited 1');
    expect(find.byKey(const Key('mismatch-A1')), findsNothing);
    expect(find.textContaining('ASHA visited on'), findsWidgets); // patient
    expect(find.text('Mark visited'), findsNothing);
  });

  testWidgets('d) Admin message shows on the ASHA screen with a badge; opening it makes Admin see Read', (t) async {
    t.view.physicalSize = const Size(1200, 3000);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    final s = await makeStore();
    await t.pumpWidget(host(Column(children: [
      Expanded(child: AshaExtras(ashaId: 'A1', store: s)),
      Expanded(child: AdminDashboard(onSwitchRole: () {}, store: s)),
    ])));
    await t.tap(find.byKey(const Key('asha-card-A1')));
    await t.pumpAndSettle();
    await t.enterText(find.byKey(const Key('admin-msg-field')), 'Please visit Amrapur today');
    await t.tap(find.byKey(const Key('admin-msg-send')));
    await t.pumpAndSettle();
    expect(find.textContaining('Unread'), findsWidgets);
    await t.pageBack();
    await t.pumpAndSettle();
    expect(s.unreadCount('A1'), 1);
    expect(find.text('1'), findsWidgets); // unread badge on the ASHA side
    await t.tap(find.byKey(const Key('msgs-tile-A1')));
    await t.pumpAndSettle();
    expect(s.unreadCount('A1'), 0);
    expect(find.text('Please visit Amrapur today'), findsOneWidget);
    await t.tap(find.byKey(const Key('asha-card-A1')));
    await t.pumpAndSettle();
    expect(find.textContaining('Read '), findsWidgets);
  });
}
