// Launch role selector + routing. The ASHA role opens the existing app unchanged.
import 'package:flutter/material.dart';
import 'admin_dashboard.dart';
import 'patient_dashboard.dart';

enum Role { patient, asha, admin }

class RoleGate extends StatefulWidget {
  /// Builds the existing ASHA app; [switchRole] is handed to it for its "Switch role" action.
  final Widget Function(VoidCallback switchRole) ashaBuilder;
  const RoleGate({super.key, required this.ashaBuilder});
  @override
  State<RoleGate> createState() => _RoleGateState();
}

class _RoleGateState extends State<RoleGate> {
  Role? role;
  void _switch() => setState(() => role = null);

  @override
  Widget build(BuildContext context) {
    switch (role) {
      case Role.asha:
        return widget.ashaBuilder(_switch);
      case Role.patient:
        return Scaffold(body: SafeArea(child: PatientDashboard(onSwitchRole: _switch)));
      case Role.admin:
        return Scaffold(body: SafeArea(child: AdminDashboard(onSwitchRole: _switch)));
      case null:
        return RoleSelectorScreen(onPick: (r) => setState(() => role = r));
    }
  }
}

class RoleSelectorScreen extends StatelessWidget {
  final void Function(Role) onPick;
  const RoleSelectorScreen({super.key, required this.onPick});

  @override
  Widget build(BuildContext context) => Scaffold(
        body: SafeArea(
          child: Padding(
            padding: const EdgeInsets.all(20),
            child: Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              const Text('सहायक Sahayak', textAlign: TextAlign.center, style: TextStyle(fontSize: 28, fontWeight: FontWeight.bold)),
              const SizedBox(height: 12),
              const Text('Who is using Sahayak?\nसहायक का उपयोग कौन कर रहा है?', textAlign: TextAlign.center, style: TextStyle(fontSize: 20)),
              const SizedBox(height: 28),
              _big(context, Icons.person, 'Patient', 'मरीज़', () => onPick(Role.patient)),
              const SizedBox(height: 16),
              _big(context, Icons.health_and_safety, 'ASHA Worker', 'आशा कार्यकर्ता', () => onPick(Role.asha)),
              const SizedBox(height: 16),
              _big(context, Icons.admin_panel_settings, 'Admin', 'एडमिन', () => onPick(Role.admin)),
            ]),
          ),
        ),
        bottomNavigationBar: const Padding(
          padding: EdgeInsets.only(bottom: 16),
          child: Text('Created by Akshay', textAlign: TextAlign.center, style: TextStyle(fontSize: 13, color: Colors.black54)),
        ),
      );

  Widget _big(BuildContext context, IconData icon, String en, String hi, VoidCallback onTap) => SizedBox(
        height: 92,
        child: FilledButton.tonal(
          onPressed: onTap,
          style: FilledButton.styleFrom(shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18))),
          child: Row(mainAxisAlignment: MainAxisAlignment.center, children: [
            Icon(icon, size: 38),
            const SizedBox(width: 16),
            Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(en, style: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold)),
              Text(hi, style: const TextStyle(fontSize: 18)),
            ]),
          ]),
        ),
      );
}
