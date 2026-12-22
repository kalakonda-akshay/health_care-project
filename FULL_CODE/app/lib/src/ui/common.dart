import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

const priorityColors = {1: Color(0xFFC62828), 2: Color(0xFFEF6C00), 3: Color(0xFF2E7D32)};

Future<void> callNumber(BuildContext context, String number) async {
  final ok = await launchUrl(Uri(scheme: 'tel', path: number));
  if (!ok && context.mounted) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Could not open the dialler for $number')));
  }
}

class OfflineBadge extends StatelessWidget {
  const OfflineBadge({super.key});
  @override
  Widget build(BuildContext context) => Chip(
        avatar: const Icon(Icons.wifi_off, size: 16),
        label: const Text('Offline'),
        visualDensity: VisualDensity.compact,
        backgroundColor: Colors.green.shade50,
      );
}

class PriorityDot extends StatelessWidget {
  final int p;
  const PriorityDot(this.p, {super.key});
  @override
  Widget build(BuildContext context) => CircleAvatar(
      radius: 13, backgroundColor: priorityColors[p], child: Text('$p', style: const TextStyle(color: Colors.white, fontSize: 13)));
}

String statusLabel(String s) => switch (s) {
      'overdue' => 'Overdue',
      'due_today' => 'Due today',
      'due_this_week' => 'This week',
      _ => s,
    };
