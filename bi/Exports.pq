(nom as text) as table =>
let
    Fichier = File.Contents(Racine & "\exports\" & nom & ".csv"),
    Source = Table.PromoteHeaders(Csv.Document(Fichier,[Delimiter=";",Encoding=65001,QuoteStyle=QuoteStyle.Csv]),[PromoteAllScalars=true]),
    Montants = List.Intersect({Table.ColumnNames(Source),{"signe","du_mois","net","reste","avoir","brut","age","budget","nb_cmd","commande","signe_mois","ancien","brut_cumul"}}),
    Types = Table.TransformColumnTypes(Source,List.Transform(Montants,each {_,Int64.Type}),"fr-FR"),
    Dates = if nom = "dossiers" then Table.TransformColumnTypes(Types,{{"signature",type date}},"fr-FR") else Table.RemoveColumns(Types,{"taux"},MissingField.Ignore)
in Dates
