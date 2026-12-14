from pathlib import Path
import sys

path = Path(sys.argv[1])
source = path.read_text(encoding="utf-8")

state_line = '    var showTopMenu by remember { mutableStateOf(false) }'
if 'var showMoreMenu by remember { mutableStateOf(false) }' not in source:
    if state_line not in source:
        raise SystemExit("Could not locate top menu state")
    source = source.replace(
        state_line,
        state_line + '\n    var showMoreMenu by remember { mutableStateOf(false) }',
        1,
    )

start = source.index("            bottomBar = {")
end = source.index("        ) { padding ->", start)

replacement = """            bottomBar = {
                Box {
                    NavigationBar(containerColor = Color(0xFF142238), contentColor = Color(0xFFE2B65C), tonalElevation = 8.dp) {
                        listOf("الرئيسية", "العمليات", "الأرصدة", "المزيد").forEachIndexed { i, label ->
                            val icon = when (i) {
                                0 -> Icons.Default.Home
                                1 -> Icons.Default.ReceiptLong
                                2 -> Icons.Default.AccountBalance
                                else -> Icons.Default.MoreVert
                            }
                            NavigationBarItem(
                                selected = if (label == "المزيد") selected !in setOf("الرئيسية", "العمليات", "الأرصدة") else selected == label,
                                onClick = { if (label == "المزيد") showMoreMenu = true else selected = label },
                                icon = { Icon(icon, contentDescription = label) },
                                label = { Text(label, fontWeight = FontWeight.SemiBold, maxLines = 1, softWrap = false) },
                                colors = NavigationBarItemDefaults.colors(
                                    selectedIconColor = Color(0xFF101B2D),
                                    selectedTextColor = Color(0xFFE2B65C),
                                    indicatorColor = Color(0xFFE2B65C),
                                    unselectedIconColor = Color(0xFFB7C5D8),
                                    unselectedTextColor = Color(0xFFB7C5D8)
                                )
                            )
                        }
                    }
                    DropdownMenu(expanded = showMoreMenu, onDismissRequest = { showMoreMenu = false }) {
                        listOf("مطابقة", "التقارير", "الديون", "المصروفات", "النسخ الاحتياطي", "الإعدادات").forEach { destination ->
                            DropdownMenuItem(
                                text = { Text(destination, maxLines = 1) },
                                onClick = { showMoreMenu = false; selected = destination }
                            )
                        }
                    }
                }
            }
"""
source = source[:start] + replacement + source[end:]
path.write_text(source, encoding="utf-8")
print("Compact Arabic navigation patch applied.")
