from pathlib import Path
import sys

main = Path(sys.argv[1])
s = main.read_text()

# Remove technical English identifiers from the exported report.
s = s.replace('add("\${it.accountName} [\${it.accountId}]: \${it.balance} \${if (it.currency == CurrencyCode.USD) "USD" else "ل.س جديدة"}")',
              'add("\${it.accountName}: \${it.balance} \${if (it.currency == CurrencyCode.USD) "دولار" else "ليرة سورية جديدة"}")')
s = s.replace('funding.forEach { add("\${it.accountId}: رصيد \${it.interfaceCredited}، نقد \${it.cashPaid} ل.س") }',
              'funding.forEach { add("\${arabicAccountName(it.accountId)}: رصيد مضاف \${it.interfaceCredited}، مبلغ مدفوع نقداً \${it.cashPaid} ليرة") }')
s = s.replace('add("\${java.text.SimpleDateFormat("yyyy-MM-dd HH:mm", java.util.Locale.US).format(java.util.Date(row.timestamp))} | \${row.type} | \${row.customerName} | \${row.description} | \${row.amount} ل.س | \${row.status}")',
              'add("\${java.text.SimpleDateFormat("yyyy/MM/dd - HH:mm", java.util.Locale("ar")).format(java.util.Date(row.timestamp))} | \${arabicTransactionType(row.type)} | \${row.customerName} | \${row.description} | \${row.amount} ليرة سورية | \${arabicStatus(row.status)}")')
s = s.replace('add("رقم المستند | التاريخ | البيان | نوع الحركة | مدين | دائن | الرصيد المتبقي")',
              'add("رقم المستند | التاريخ | البيان | نوع الحركة | المبلغ المدين | المبلغ الدائن | الرصيد المتبقي")')
s = s.replace('ledger.forEach { add("\${it.documentNumber} | \${dateFormat.format(java.util.Date(it.timestamp))} | \${it.description} | \${it.transactionType} | \${it.debit} | \${it.credit} | \${it.runningBalance}") }',
              'ledger.forEach { add("رقم المستند: \${it.documentNumber} | التاريخ: \${dateFormat.format(java.util.Date(it.timestamp))} | البيان: \${it.description} | الحركة: \${arabicTransactionType(it.transactionType)} | مدين: \${it.debit} ليرة | دائن: \${it.credit} ليرة | الرصيد: \${it.runningBalance} ليرة") }')

start = s.find('private fun writeReportPdf(context: Context, uri: Uri, lines: List<String>) {')
end = s.find('\n@Composable\nprivate fun ChoiceField', start)
if start < 0 or end < 0:
    raise SystemExit("Could not locate PDF writer")

replacement = r'''
private fun arabicTransactionType(value: String): String = when (value.uppercase()) {
    "CUSTOMER_INVOICE" -> "فاتورة آجلة"
    "CUSTOMER_COLLECTION" -> "قبض دفعة من زبون"
    "FX_CUSTOMER_COLLECTION" -> "قبض دفعة بالدولار"
    "DAILY_EXPENSE" -> "مصروف يومي"
    "INTERFACE_FUNDING" -> "تغذية واجهة"
    "SHAM_CASH_TRANSFER" -> "حوالة شام كاش"
    "INTERNET_PAYMENT" -> "تسديد فاتورة إنترنت"
    "SIRITEL_PAYMENT" -> "تسديد سيريتل"
    "MTN_PAYMENT" -> "تسديد إم تي إن"
    "GOVERNMENT_BILL" -> "تسديد فاتورة حكومية"
    "SALE" -> "مبيعات"
    "PURCHASE" -> "مشتريات"
    else -> "حركة مالية"
}

private fun arabicStatus(value: String): String = when (value.uppercase()) {
    "POSTED" -> "مثبتة"
    "REVERSED" -> "ملغاة بقيد عكسي"
    "PENDING" -> "قيد الانتظار"
    else -> "مسجلة"
}

private fun arabicAccountName(value: String): String = when (value.uppercase()) {
    "SHAM_FAYAD" -> "محفظة شام كاش فياض"
    "SHAM_KHALED" -> "محفظة شام كاش خالد"
    "CASH_SYP" -> "الصندوق النقدي"
    "CASH_USD" -> "صندوق الدولار"
    else -> "واجهة دفع"
}

/** تقرير عربي واضح باتجاه RTL مع عناوين وأقسام وبطاقات تفاصيل قابلة للقراءة. */
private fun writeReportPdf(context: Context, uri: Uri, lines: List<String>) {
    val document = PdfDocument()
    val pageWidth = 595
    val pageHeight = 842
    val margin = 38f
    val contentWidth = (pageWidth - margin * 2).toInt()
    val navy = android.graphics.Color.rgb(24, 49, 83)
    val bodyPaint = TextPaint(Paint.ANTI_ALIAS_FLAG).apply { textSize = 12.5f; color = android.graphics.Color.rgb(35, 42, 52) }
    val sectionPaint = TextPaint(Paint.ANTI_ALIAS_FLAG).apply { textSize = 14f; color = navy; isFakeBoldText = true }
    var pageNumber = 0
    var page: PdfDocument.Page? = null
    var canvas: android.graphics.Canvas? = null
    var y = 0f

    fun footer() {
        canvas?.drawText("صفحة $pageNumber", pageWidth - margin, pageHeight - 18f,
            Paint(Paint.ANTI_ALIAS_FLAG).apply { textSize = 9f; color = android.graphics.Color.GRAY; textAlign = Paint.Align.RIGHT })
    }
    fun newPage() {
        if (pageNumber > 0) {
            footer()
            document.finishPage(page!!)
        }
        pageNumber++
        page = document.startPage(PdfDocument.PageInfo.Builder(pageWidth, pageHeight, pageNumber).create())
        canvas = page!!.canvas
        canvas!!.drawColor(android.graphics.Color.WHITE)
        canvas!!.drawRect(0f, 0f, pageWidth.toFloat(), 82f,
            Paint(Paint.ANTI_ALIAS_FLAG).apply { color = navy })
        canvas!!.drawText("نظام العرّاب المحاسبي", pageWidth - margin, 48f,
            Paint(Paint.ANTI_ALIAS_FLAG).apply {
                color = android.graphics.Color.WHITE; textSize = 20f
                typeface = android.graphics.Typeface.create("sans-serif", android.graphics.Typeface.BOLD)
                textAlign = Paint.Align.RIGHT
            })
        y = 108f
    }
    try {
        newPage()
        lines.forEachIndexed { index, raw ->
            val line = raw.trim()
            if (line.isBlank()) return@forEachIndexed
            val isSection = index == 0 || line.endsWith(":") || line.startsWith("تقرير") ||
                line.startsWith("كشف") || line.startsWith("ملخص")
            if (isSection) {
                val layout = buildRtlLayout(line, sectionPaint, contentWidth - 20)
                val h = layout.height + 16f
                if (y + h + 35f > pageHeight) newPage()
                canvas!!.drawRoundRect(margin, y - 5f, pageWidth - margin, y + h, 8f, 8f,
                    Paint(Paint.ANTI_ALIAS_FLAG).apply { color = android.graphics.Color.rgb(239, 243, 248) })
                canvas!!.save(); canvas!!.translate(margin + 10f, y + 3f)
                layout.draw(canvas!!); canvas!!.restore()
                y += h + 8f
            } else {
                val cells = line.split('|').map { it.trim() }.filter { it.isNotBlank() }
                val readable = if (cells.size > 1) cells.joinToString("\n") { "•  $it" } else line
                val layout = buildRtlLayout(readable, bodyPaint, contentWidth - 18)
                val h = layout.height + 14f
                if (y + h + 35f > pageHeight) newPage()
                canvas!!.drawRoundRect(margin, y - 3f, pageWidth - margin, y + h, 6f, 6f,
                    Paint(Paint.ANTI_ALIAS_FLAG).apply { color = android.graphics.Color.rgb(250, 251, 253) })
                canvas!!.save(); canvas!!.translate(margin + 9f, y + 4f)
                layout.draw(canvas!!); canvas!!.restore()
                y += h + 5f
            }
        }
        footer()
        document.finishPage(page!!)
        context.contentResolver.openOutputStream(uri)?.use { document.writeTo(it) }
            ?: error("تعذر إنشاء ملف التقرير")
    } finally {
        document.close()
    }
}
'''
s = s[:start] + replacement + s[end:]
main.write_text(s)

gradle = next(parent / "build.gradle.kts" for parent in main.parents if (parent / "build.gradle.kts").exists())
g = gradle.read_text().replace('versionCode = 10', 'versionCode = 11').replace('versionName = "2.5.1"', 'versionName = "2.5.2"')
gradle.write_text(g)
print("Arabic PDF layout patch applied; version 2.5.2")
