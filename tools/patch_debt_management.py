from pathlib import Path
import sys
p=Path(sys.argv[1])
dbf=p/'app/src/main/java/com/alarab/accounting/data/AlArrabDatabase.kt'
ops=p/'app/src/main/java/com/alarab/accounting/accounting/BusinessOperations.kt'
main=p/'app/src/main/java/com/alarab/accounting/MainActivity.kt'

s=dbf.read_text()
if 'createCustomerRegistry(db)' not in s:
 s=s.replace('            createDocumentSequence(db)\n            db.setTransactionSuccessful()','            createDocumentSequence(db)\n            createCustomerRegistry(db)\n            db.setTransactionSuccessful()',1)
 s=s.replace('        createDocumentSequence(db)\n    }\n\n    private fun createCurrencySettings','        createDocumentSequence(db)\n        createCustomerRegistry(db)\n    }\n\n    private fun createCurrencySettings',1)
if 'private fun createCustomerRegistry' not in s:
 block='''    private fun createCustomerRegistry(db: SQLiteDatabase) {
        db.execSQL("""CREATE TABLE IF NOT EXISTS customer_registry (
            customer_name TEXT PRIMARY KEY NOT NULL, phone TEXT NOT NULL DEFAULT '',
            created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL
        )""".trimIndent())
    }

    fun saveCustomer(name: String, phone: String = "") {
        val clean=name.trim(); require(clean.isNotBlank()) { "اسم الزبون مطلوب" }
        val db=writableDatabase; val now=System.currentTimeMillis()
        val exists=db.rawQuery("SELECT 1 FROM customer_registry WHERE customer_name=?",arrayOf(clean)).use{it.moveToFirst()}
        val values=ContentValues().apply {
            put("phone",phone.trim());put("updated_at",now)
            if(!exists){put("customer_name",clean);put("created_at",now)}
        }
        if(exists) db.update("customer_registry",values,"customer_name=?",arrayOf(clean))
        else db.insertOrThrow("customer_registry",null,values)
    }

    fun customerDirectory(): List<Pair<String,String>> {
        val rows=mutableListOf<Pair<String,String>>()
        readableDatabase.rawQuery("SELECT customer_name,phone FROM customer_registry ORDER BY customer_name COLLATE NOCASE",null).use{c->
            while(c.moveToNext()) rows += c.getString(0) to c.getString(1)
        }
        return rows
    }

'''
 marker='    private fun createSchema(db: SQLiteDatabase) {'
 if marker not in s: raise SystemExit('DB marker missing')
 s=s.replace(marker,block+marker,1)
dbf.write_text(s)

s=ops.read_text()
if 'fun recordCustomerInvoice(' not in s:
 block='''    fun recordCustomerInvoice(customerName: String, phone: String, description: String, amount: Long): PostingResult {
        require(customerName.isNotBlank() && description.isNotBlank() && amount>0)
        val ref=java.util.UUID.randomUUID().toString()
        return engine.post(NewTransaction("CUSTOMER-INVOICE:$ref","CUSTOMER_INVOICE",
            "فاتورة آجلة: " + description.trim(),customerName.trim(),phone.trim().ifBlank { null },CurrencyCode.SYP_NEW,
            listOf(Posting("RECEIVABLES",debit=amount,currency=CurrencyCode.SYP_NEW),
                   Posting("REVENUE",credit=amount,currency=CurrencyCode.SYP_NEW))))
    }

'''
 marker='    fun internetInvoice('
 if marker not in s: raise SystemExit('Operations marker missing')
 s=s.replace(marker,block+marker,1)
ops.write_text(s)

s=main.read_text()
needle='''    var refresh by remember { mutableIntStateOf(0) }
    LaunchedEffect(database, search, refresh) {
        customers = withContext(Dispatchers.IO) { AccountingQueries(database).debtCustomers(search.trim()) }
        if (selected.isNotBlank()) ledger = withContext(Dispatchers.IO) { AccountingQueries(database).customerDebtLedger(selected) }
    }
'''
replace='''    var refresh by remember { mutableIntStateOf(0) }
    var directory by remember { mutableStateOf(emptyList<Pair<String,String>>()) }
    var showAdd by remember { mutableStateOf(false) }
    var showInvoice by remember { mutableStateOf(false) }
    var showCollect by remember { mutableStateOf(false) }
    var busy by remember { mutableStateOf(false) }
    var customerName by remember { mutableStateOf("") }
    var phone by remember { mutableStateOf("") }
    var description by remember { mutableStateOf("") }
    var amount by remember { mutableStateOf("") }
    var cash by remember { mutableStateOf("") }
    var fayad by remember { mutableStateOf("") }
    var khaled by remember { mutableStateOf("") }
    LaunchedEffect(database, search, selected, refresh) {
        val data=withContext(Dispatchers.IO){Triple(AccountingQueries(database).debtCustomers(search.trim()),database.customerDirectory(),if(selected.isNotBlank()) AccountingQueries(database).customerDebtLedger(selected) else emptyList())}
        customers=data.first;directory=data.second;ledger=data.third
    }
'''
if needle not in s: raise SystemExit('Debt state marker missing')
s=s.replace(needle,replace,1)
needle='''    LazyColumn(modifier.fillMaxSize().padding(16.dp), verticalArrangement=Arrangement.spacedBy(10.dp)) {
        item { Text("تقارير الديون", style=MaterialTheme.typography.headlineSmall, fontWeight=FontWeight.ExtraBold) }
'''
block='''    if(showAdd) AlertDialog(onDismissRequest={if(!busy)showAdd=false},title={Text("إضافة زبون")},text={Column {
        OutlinedTextField(customerName,{customerName=it},label={Text("اسم الزبون")})
        OutlinedTextField(phone,{phone=it},label={Text("رقم الهاتف")})
    }},confirmButton={Button(enabled=!busy&&customerName.isNotBlank(),onClick={busy=true;scope.launch {
        val r=withContext(Dispatchers.IO){runCatching{database.saveCustomer(customerName,phone)}}
        status=if(r.isSuccess)"تم حفظ الزبون" else r.exceptionOrNull()?.message?:"تعذر الحفظ"
        busy=false;if(r.isSuccess){showAdd=false;refresh++}
    }}){Text("حفظ")}},dismissButton={TextButton(onClick={showAdd=false}){Text("إلغاء")}})
    if(showInvoice) AlertDialog(onDismissRequest={if(!busy)showInvoice=false},title={Text("فاتورة آجلة")},text={Column {
        OutlinedTextField(customerName,{customerName=it},label={Text("اسم الزبون")})
        OutlinedTextField(phone,{phone=it},label={Text("الهاتف")})
        OutlinedTextField(description,{description=it},label={Text("بيان الفاتورة")})
        OutlinedTextField(amount,{amount=it.filter(Char::isDigit)},label={Text("المبلغ بالليرة الجديدة")},keyboardOptions=KeyboardOptions(keyboardType=KeyboardType.Number))
    }},confirmButton={Button(enabled=!busy&&customerName.isNotBlank()&&description.isNotBlank()&&(amount.toLongOrNull()?:0)>0,onClick={busy=true;scope.launch {
        val r=withContext(Dispatchers.IO){runCatching{database.saveCustomer(customerName,phone);BusinessOperations(database).recordCustomerInvoice(customerName,phone,description,amount.toLong())}}
        status=when(val x=r.getOrNull()){is PostingResult.Saved->"تم تسجيل الفاتورة رقم "+x.documentNumber;PostingResult.Duplicate->"الفاتورة مكررة";else->r.exceptionOrNull()?.message?:"تعذر التسجيل"}
        busy=false;if(r.isSuccess){showInvoice=false;description="";amount="";refresh++}
    }}){Text("تسجيل")}},dismissButton={TextButton(onClick={showInvoice=false}){Text("إلغاء")}})
    if(showCollect) AlertDialog(onDismissRequest={if(!busy)showCollect=false},title={Text("قبض دفعة")},text={Column {
        OutlinedTextField(customerName,{customerName=it},label={Text("اسم الزبون")})
        OutlinedTextField(cash,{cash=it.filter(Char::isDigit)},label={Text("نقداً")},keyboardOptions=KeyboardOptions(keyboardType=KeyboardType.Number))
        OutlinedTextField(fayad,{fayad=it.filter(Char::isDigit)},label={Text("شام كاش فياض")},keyboardOptions=KeyboardOptions(keyboardType=KeyboardType.Number))
        OutlinedTextField(khaled,{khaled=it.filter(Char::isDigit)},label={Text("شام كاش خالد")},keyboardOptions=KeyboardOptions(keyboardType=KeyboardType.Number))
    }},confirmButton={Button(enabled=!busy&&customerName.isNotBlank()&&((cash.toLongOrNull()?:0)+(fayad.toLongOrNull()?:0)+(khaled.toLongOrNull()?:0)>0),onClick={busy=true;scope.launch {
        val r=withContext(Dispatchers.IO){runCatching{database.saveCustomer(customerName);BusinessOperations(database).receiveCustomerPayment(cash.toLongOrNull()?:0,fayad.toLongOrNull()?:0,khaled.toLongOrNull()?:0,customerName,"COLLECTION-"+java.util.UUID.randomUUID())}}
        status=when(val x=r.getOrNull()){is PostingResult.Saved->"تم تسجيل الدفعة رقم "+x.documentNumber;PostingResult.Duplicate->"الدفعة مكررة";else->r.exceptionOrNull()?.message?:"تعذر القبض"}
        busy=false;if(r.isSuccess){showCollect=false;cash="";fayad="";khaled="";refresh++}
    }}){Text("تأكيد القبض")}},dismissButton={TextButton(onClick={showCollect=false}){Text("إلغاء")}})
    LazyColumn(modifier.fillMaxSize().padding(16.dp), verticalArrangement=Arrangement.spacedBy(10.dp)) {
        item { Text("إدارة الديون والزبائن",style=MaterialTheme.typography.headlineSmall,fontWeight=FontWeight.ExtraBold) }
        item { Row(horizontalArrangement=Arrangement.spacedBy(8.dp),modifier=Modifier.fillMaxWidth()) {
            Button(onClick={customerName="";phone="";showAdd=true},modifier=Modifier.weight(1f)){Text("إضافة زبون")}
            OutlinedButton(onClick={if(selected.isNotBlank())customerName=selected;description="";amount="";showInvoice=true},modifier=Modifier.weight(1f)){Text("فاتورة آجلة")}
        } }
        item { Button(onClick={if(selected.isNotBlank())customerName=selected;cash="";fayad="";khaled="";showCollect=true},modifier=Modifier.fillMaxWidth()){Text("قبض دفعة من زبون")} }
        item { Text("الزبائن المحفوظون",fontWeight=FontWeight.Bold) }
        items(directory){(name,mobile)->Card(onClick={selected=name;customerName=name;phone=mobile}){ListItem(headlineContent={Text(name)},supportingContent={Text(mobile.ifBlank{"بدون رقم هاتف"})})}}
        item { Text("تقارير الديون", style=MaterialTheme.typography.titleLarge, fontWeight=FontWeight.ExtraBold) }
'''
if needle not in s: raise SystemExit('Debt UI insertion marker missing')
s=s.replace(needle,block,1)
main.write_text(s)
g=p/'app/build.gradle.kts'
v=g.read_text().replace('versionCode = 9','versionCode = 10').replace('versionName = "2.5.0"','versionName = "2.5.1"')
g.write_text(v)
print('Debt management patch applied')
