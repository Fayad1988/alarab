from pathlib import Path
import sys

main = Path(sys.argv[1])
s = main.read_text(encoding="utf-8")

old_rows = 'ledger.forEach { add("${it.documentNumber} | ${dateFormat.format(java.util.Date(it.timestamp))} | ${it.description} | ${it.transactionType} | ${it.debit} | ${it.credit} | ${it.runningBalance}") }'
new_rows = 'ledger.forEach { add("${it.documentNumber} | ${dateFormat.format(java.util.Date(it.timestamp))} | ${it.description} | ${arabicDebtMovementType(it.transactionType)} | ${it.debit} | ${it.credit} | ${it.runningBalance}") }'
s = s.replace('رقم المستند | التاريخ | البيان | نوع الحركة | مدين | دائن | الرصيد المتبقي',
              'رقم المستند | التاريخ والساعة | البيان | نوع الحركة | المبلغ المدين | المبلغ الدائن | الرصيد المتبقي')
s = s.replace(old_rows, new_rows)

old_launcher = '''    val pdfLauncher = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/pdf")) { uri ->
        if (uri != null) scope.launch { val result=withContext(Dispatchers.IO){runCatching{writeReportPdf(context,uri,exportLines)}}; status=if(result.isSuccess) "تم حفظ كشف الديون PDF" else "تعذر تصدير PDF: ${result.exceptionOrNull()?.message}" }
    }
'''
new_launcher = '''    val pdfLauncher = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/pdf")) { uri ->
        if (uri != null) scope.launch {
            val result = withContext(Dispatchers.IO) {
                runCatching {
                    if (selected.isBlank()) writeReportPdf(context, uri, exportLines)
                    else writeDebtLedgerPdf(context, uri, selected, ledger)
                }
            }
            status = if (result.isSuccess) "تم حفظ كشف الديون PDF" else "تعذر تصدير PDF: ${result.exceptionOrNull()?.message}"
        }
    }
'''
if old_launcher not in s:
    raise SystemExit("PDF launcher source mismatch; refusing unsafe edit")
s = s.replace(old_launcher, new_launcher, 1)

marker = "private fun xmlEscape(value: String): String = value"
if "private fun writeDebtLedgerPdf(" not in s:
    helper = r'''private fun arabicDebtMovementType(value: String): String = when (value.trim().uppercase().replace(' ', '_').replace('-', '_')) {
    "CUSTOMER_INVOICE" -> "فاتورة آجلة"
    "CUSTOMER_COLLECTION" -> "قبض دفعة من الزبون"
    "FX_CUSTOMER_COLLECTION" -> "قبض دفعة بالدولار"
    else -> if (value.startsWith("REVERSAL_")) "قيد عكسي / إلغاء" else "حركة على حساب الزبون"
}

/** Arabic RTL customer debt statement; each row uses its own stored transaction timestamp. */
private fun writeDebtLedgerPdf(context: Context, uri: Uri, customerName: String, entries: List<DebtLedgerEntry>) {
    val pageWidth = 842
    val pageHeight = 595
    val margin = 26f
    val tableWidth = pageWidth - margin * 2
    val widths = floatArrayOf(95f, 80f, 80f, 115f, 165f, 150f, 105f)
    require(widths.sum() <= tableWidth + 0.5f) { "عرض أعمدة الكشف غير صحيح" }
    val doc = PdfDocument()
    val headerPaint = TextPaint(Paint.ANTI_ALIAS_FLAG).apply { color = android.graphics.Color.WHITE; textSize = 10.5f; isFakeBoldText = true }
    val cellPaint = TextPaint(Paint.ANTI_ALIAS_FLAG).apply { color = android.graphics.Color.rgb(30, 39, 52); textSize = 10.5f }
    val titlePaint = TextPaint(Paint.ANTI_ALIAS_FLAG).apply { color = android.graphics.Color.rgb(24, 49, 83); textSize = 19f; isFakeBoldText = true }
    val metaPaint = TextPaint(Paint.ANTI_ALIAS_FLAG).apply { color = android.graphics.Color.rgb(55, 65, 81); textSize = 11.5f }
    val borderPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = android.graphics.Color.rgb(205, 214, 226); style = Paint.Style.STROKE; strokeWidth = 0.8f }
    val headFill = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = android.graphics.Color.rgb(24, 49, 83) }
    val altFill = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = android.graphics.Color.rgb(242, 246, 250) }
    val whiteFill = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = android.graphics.Color.WHITE }
    val dateFormat = java.text.SimpleDateFormat("yyyy/MM/dd  HH:mm", java.util.Locale("ar"))
    var pageNumber = 0
    var page: PdfDocument.Page? = null
    var canvas: android.graphics.Canvas? = null
    var y = 0f

    fun layout(text: String, paint: TextPaint, width: Int): StaticLayout =
        StaticLayout.Builder.obtain(text, 0, text.length, paint, width.coerceAtLeast(12))
            .setAlignment(Layout.Alignment.ALIGN_CENTER)
            .setTextDirection(TextDirectionHeuristics.RTL)
            .setIncludePad(false)
            .setLineSpacing(2f, 1f)
            .build()

    fun cell(text: String, x: Float, top: Float, width: Float, height: Float, paint: TextPaint, fill: Paint) {
        canvas!!.drawRect(x, top, x + width, top + height, fill)
        canvas!!.drawRect(x, top, x + width, top + height, borderPaint)
        val textLayout = layout(text, paint, (width - 8f).toInt())
        canvas!!.save()
        canvas!!.translate(x + 4f, top + ((height - textLayout.height).coerceAtLeast(0f) / 2f))
        textLayout.draw(canvas!!)
        canvas!!.restore()
    }

    fun tableHeader() {
        val labels = listOf("الرصيد", "الدائن", "المدين", "نوع الحركة", "البيان", "التاريخ والساعة", "رقم المستند")
        var x = margin
        labels.forEachIndexed { index, label -> cell(label, x, y, widths[index], 34f, headerPaint, headFill); x += widths[index] }
        y += 34f
    }

    fun newPage() {
        if (page != null) {
            canvas!!.drawText("صفحة $pageNumber", pageWidth - margin, pageHeight - 14f,
                Paint(Paint.ANTI_ALIAS_FLAG).apply { textSize = 9f; color = android.graphics.Color.GRAY; textAlign = Paint.Align.RIGHT })
            doc.finishPage(page!!)
        }
        pageNumber++
        page = doc.startPage(PdfDocument.PageInfo.Builder(pageWidth, pageHeight, pageNumber).create())
        canvas = page!!.canvas
        canvas!!.drawColor(android.graphics.Color.WHITE)
        val title = layout("كشف حساب الديون", titlePaint, tableWidth.toInt())
        canvas!!.save(); canvas!!.translate(margin, 20f); title.draw(canvas!!); canvas!!.restore()
        val customer = layout("اسم الزبون: $customerName", metaPaint, tableWidth.toInt())
        canvas!!.save(); canvas!!.translate(margin, 52f); customer.draw(canvas!!); canvas!!.restore()
        val currency = layout("العملة: الليرة السورية الجديدة", metaPaint, tableWidth.toInt())
        canvas!!.save(); canvas!!.translate(margin, 72f); currency.draw(canvas!!); canvas!!.restore()
        y = 105f
        tableHeader()
    }

    try {
        newPage()
        entries.forEachIndexed { rowIndex, entry ->
            val cells = listOf(
                entry.runningBalance.toString(), entry.credit.toString(), entry.debit.toString(),
                arabicDebtMovementType(entry.transactionType), entry.description.ifBlank { "—" },
                dateFormat.format(java.util.Date(entry.timestamp)), entry.documentNumber.ifBlank { "—" }
            )
            val rowHeight = cells.mapIndexed { i, value -> layout(value, cellPaint, (widths[i] - 8f).toInt()).height }
                .maxOrNull()?.toFloat()?.coerceAtLeast(30f)?.plus(10f) ?: 40f
            if (y + rowHeight > pageHeight - 34f) newPage()
            var x = margin
            cells.forEachIndexed { i, value ->
                cell(value, x, y, widths[i], rowHeight, cellPaint, if (rowIndex % 2 == 0) whiteFill else altFill)
                x += widths[i]
            }
            y += rowHeight
        }
        val debitTotal = entries.sumOf { it.debit }
        val creditTotal = entries.sumOf { it.credit }
        val balance = entries.lastOrNull()?.runningBalance ?: 0L
        if (y + 70f > pageHeight - 30f) newPage()
        y += 10f
        val totals = layout("إجمالي المدين: $debitTotal     إجمالي الدائن: $creditTotal     الرصيد النهائي: $balance ليرة سورية جديدة", titlePaint, tableWidth.toInt())
        canvas!!.save(); canvas!!.translate(margin, y); totals.draw(canvas!!); canvas!!.restore()
        canvas!!.drawText("صفحة $pageNumber", pageWidth - margin, pageHeight - 14f,
            Paint(Paint.ANTI_ALIAS_FLAG).apply { textSize = 9f; color = android.graphics.Color.GRAY; textAlign = Paint.Align.RIGHT })
        doc.finishPage(page!!)
        context.contentResolver.openOutputStream(uri)?.use { doc.writeTo(it) } ?: error("تعذر إنشاء ملف PDF")
    } finally {
        doc.close()
    }
}

'''
    s = s.replace(marker, helper + marker, 1)

main.write_text(s, encoding="utf-8")
gradle = next(parent / "app/build.gradle.kts" for parent in main.parents if (parent / "app/build.gradle.kts").exists())
g = gradle.read_text(encoding="utf-8")
import re
g = re.sub(r'versionCode\s*=\s*\d+', 'versionCode = 12', g, count=1)
g = re.sub(r'versionName\s*=\s*"[^"]+"', 'versionName = "2.5.3"', g, count=1)
gradle.write_text(g, encoding="utf-8")
print("Arabic customer debt PDF table patch applied; version 2.5.3")
