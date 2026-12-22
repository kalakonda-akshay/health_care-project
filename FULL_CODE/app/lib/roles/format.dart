import 'package:flutter/material.dart';

const _months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

String fmtTime(DateTime t) =>
    '${t.day} ${_months[t.month - 1]}, ${t.hour.toString().padLeft(2, '0')}:${t.minute.toString().padLeft(2, '0')}';

class DemoChip extends StatelessWidget {
  const DemoChip({super.key});
  @override
  Widget build(BuildContext context) => Chip(
        label: const Text('Demo data', style: TextStyle(fontSize: 12)),
        visualDensity: VisualDensity.compact,
        backgroundColor: Colors.amber.shade100,
      );
}

/// Title row used by the Patient and Admin dashboards: name, demo chip, Switch role.
class RoleHeader extends StatelessWidget {
  final String title;
  final VoidCallback onSwitch;
  const RoleHeader({super.key, required this.title, required this.onSwitch});
  @override
  Widget build(BuildContext context) => Row(children: [
        Expanded(child: Text(title, style: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold))),
        const DemoChip(),
        const SizedBox(width: 4),
        TextButton.icon(onPressed: onSwitch, icon: const Icon(Icons.swap_horiz), label: const Text('Switch role')),
      ]);
}
