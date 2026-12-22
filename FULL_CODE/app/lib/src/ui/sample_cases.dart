// "Attach case sheet": three SAMPLE case sheets for the demo. The photo is NOT read by the app. Each sample comes with
// its case details typed in; the summary is produced by the normal Sahayak pipeline (danger rules first, then protocol).
import 'package:flutter/material.dart';

class SampleCase {
  final String title, asset, details;
  const SampleCase(this.title, this.asset, this.details);
}

const sampleCases = <SampleCase>[
  SampleCase('Pregnancy - S. Lakshmi, 24 yrs', 'assets/cases/pregnancy.png',
      'Sample case: Lakshmi, 24 years. No bleeding and baby is moving. 5 months pregnant with lower abdominal pain since 1 day, nausea and vomiting 2 times.'),
  SampleCase('Chest pain - R. Kumar, 52 yrs', 'assets/cases/chest_pain.png',
      'Sample case: Kumar, 52 years. Chest pain for 2 hours, central pressure-like, spreading to the left arm, with sweating and mild breathlessness. Known hypertension. BP 150/96.'),
  SampleCase('Diarrhoea - M. Revathi, 28 yrs', 'assets/cases/diarrhoea.png',
      'Sample case: Revathi, 28 years. Loose stools for 2 days with mild dehydration. What should the ASHA do?'),
];

/// Shows the list of sample sheets; returns the case details text to ask, or null.
Future<String?> pickSampleCase(BuildContext context) {
  return showModalBottomSheet<String>(
    context: context,
    isScrollControlled: true,
    builder: (ctx) => SafeArea(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          const Text('Attach case sheet', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
          const SizedBox(height: 4),
          const Text('Sample cases for the demo. The photo is not read by the app; the summary comes from the case details and the protocol rules.',
              style: TextStyle(fontSize: 12)),
          const SizedBox(height: 8),
          for (final c in sampleCases)
            ListTile(
              leading: ClipRRect(borderRadius: BorderRadius.circular(6), child: Image.asset(c.asset, width: 40, height: 56, fit: BoxFit.cover, alignment: Alignment.topCenter)),
              title: Text(c.title),
              subtitle: const Text('Sample case'),
              trailing: const Icon(Icons.chevron_right),
              onTap: () async {
                final go = await showDialog<bool>(
                  context: ctx,
                  builder: (d) => AlertDialog(
                    title: Text(c.title, style: const TextStyle(fontSize: 15)),
                    content: SingleChildScrollView(
                      child: Column(mainAxisSize: MainAxisSize.min, children: [
                        const Text('SAMPLE CASE: the photo is shown, not read.', style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold)),
                        const SizedBox(height: 6),
                        Image.asset(c.asset),
                      ]),
                    ),
                    actions: [
                      TextButton(onPressed: () => Navigator.pop(d, false), child: const Text('Cancel')),
                      FilledButton(onPressed: () => Navigator.pop(d, true), child: const Text('Generate summary')),
                    ],
                  ),
                );
                if (go == true && ctx.mounted) Navigator.pop(ctx, c.details);
              },
            ),
        ]),
      ),
    ),
  );
}
