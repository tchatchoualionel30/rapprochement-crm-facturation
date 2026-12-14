let
    Source = Csv.Document(File.Contents(Racine & "\data\crm_affaires.csv"),[Delimiter=";", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Entetes = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Types = Table.TransformColumnTypes(Entetes, {{"id_affaire", type text},{"agence",type text},{"statut", type text},{"montant_ht",Int64.Type}}, "fr-FR"),
    Normalise = Table.TransformColumns(Types,{
        {"agence", each Text.Proper(Text.Trim(_), "fr-FR"), type text},
        {"statut", each if List.Contains({"SIGNÉ","GAGNÉE"}, Text.Upper(Text.Trim(_),"fr-FR")) then "Signé" else Text.Proper(Text.Trim(_)),type text},
        {"date_signature", each if _ = null or _="" then null else Date.FromText(_,[Format="yyyy-MM-dd"]),type nullable date}}),
    Refs = Table.PromoteHeaders(Csv.Document(File.Contents(Racine & "\data\référentiel_agences.csv"),[Delimiter=";",Encoding=65001]),[PromoteAllScalars=true]),
    Liees = Table.NestedJoin(Normalise,{"agence"},Refs,{"agence"},"AgenceRef",JoinKind.LeftOuter),
    Codes = Table.ExpandTableColumn(Liees,"AgenceRef",{"code"},{"code_agence"}),
    Multiplicite = Table.Group(Codes, {"id_affaire"}, {{"occurrences", each Table.RowCount(_),Int64.Type}}),
    Revue = Table.NestedJoin(Codes,{"id_affaire"},Multiplicite,{"id_affaire"},"Stats",JoinKind.LeftOuter),
    Resultat = Table.ExpandTableColumn(Revue,"Stats",{"occurrences"},{"occurrences"})
in
    Resultat
