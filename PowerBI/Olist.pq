let
    FilePath = "C:\Users\prath\AppData\Local\RetailIQ_Local\PowerBI\Olist.csv",
    Input = Csv.Document(File.Contents(FilePath),[Delimiter=",",Encoding=65001,QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Input,[PromoteAllScalars=true]),
    Types = Table.TransformColumnTypes(Headers,{{"MonthStart",type date},{"State", type text},{"Category",type text},{"Buyer type",type text},{"Payments (BRL)", Currency.Type}} & List.Transform(List.Skip(Table.ColumnNames(Headers),5),each {_,Int64.Type}),"en-US")
in
    Types
