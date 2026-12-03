using System.ComponentModel;
using System.Text;
using System.Xml.Linq;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

namespace SharpLearn.Services;

public sealed record CompletionItemDto(
    string Label, string Kind, string Detail, string Doc, string SortText, string InsertText);

public sealed record CompletionListDto(int ReplaceStart, int ReplaceEnd, List<CompletionItemDto> Items);

public sealed record HoverDto(string Markdown, int Start, int End);

public sealed record SignatureParamDto(int Start, int End, string Doc);

public sealed record SignatureDto(string Label, string Doc, List<SignatureParamDto> Parameters);

public sealed record SignatureHelpDto(List<SignatureDto> Signatures, int ActiveSignature, int ActiveParameter);

/// <summary>
/// Подсказки редактора на "чистом" Roslyn (без Workspaces):
/// автодополнение, всплывающие описания, подсказки параметров, ошибки.
/// </summary>
public sealed class IntelliService(CompilerService compiler)
{
    static readonly string[] Keywords =
    {
        "abstract", "as", "base", "bool", "break", "byte", "case", "catch", "char", "checked", "class", "const",
        "continue", "decimal", "default", "delegate", "do", "double", "else", "enum", "event", "explicit",
        "extern", "false", "finally", "fixed", "float", "for", "foreach", "goto", "if", "implicit", "in", "int",
        "interface", "internal", "is", "lock", "long", "namespace", "new", "null", "object", "operator", "out",
        "override", "params", "private", "protected", "public", "readonly", "record", "ref", "return", "sbyte",
        "sealed", "short", "sizeof", "static", "string", "struct", "switch", "this", "throw", "true", "try",
        "typeof", "uint", "ulong", "unchecked", "unsafe", "ushort", "using", "var", "virtual", "void",
        "volatile", "while", "async", "await", "yield", "when", "where", "nameof", "and", "or", "not", "with",
        "init", "get", "set", "required", "dynamic"
    };

    // Часто нужные новичку члены поднимаем наверх списка
    static readonly HashSet<string> Popular = new()
    {
        "WriteLine", "Write", "ReadLine", "Parse", "TryParse", "Length", "Count", "Add", "Split", "Join",
        "ToString", "Contains", "Substring", "IndexOf", "Replace", "Trim", "ToUpper", "ToLower", "Sqrt", "Pow",
        "Abs", "Max", "Min", "Sum", "Select", "Where", "OrderBy", "ToArray", "ToList", "Sort", "Remove", "ContainsKey",
        "TryGetValue", "Keys", "Values", "Push", "Pop", "Peek", "Enqueue", "Dequeue", "Round", "PI", "MaxValue", "MinValue",
    };

    static readonly SymbolDisplayFormat Fmt = new(
        globalNamespaceStyle: SymbolDisplayGlobalNamespaceStyle.Omitted,
        typeQualificationStyle: SymbolDisplayTypeQualificationStyle.NameAndContainingTypes,
        genericsOptions: SymbolDisplayGenericsOptions.IncludeTypeParameters,
        memberOptions: SymbolDisplayMemberOptions.IncludeParameters | SymbolDisplayMemberOptions.IncludeType |
                       SymbolDisplayMemberOptions.IncludeContainingType | SymbolDisplayMemberOptions.IncludeRef |
                       SymbolDisplayMemberOptions.IncludeConstantValue,
        delegateStyle: SymbolDisplayDelegateStyle.NameAndSignature,
        extensionMethodStyle: SymbolDisplayExtensionMethodStyle.Default,
        parameterOptions: SymbolDisplayParameterOptions.IncludeType | SymbolDisplayParameterOptions.IncludeName |
                          SymbolDisplayParameterOptions.IncludeDefaultValue | SymbolDisplayParameterOptions.IncludeParamsRefOut,
        propertyStyle: SymbolDisplayPropertyStyle.ShowReadWriteDescriptor,
        localOptions: SymbolDisplayLocalOptions.IncludeType | SymbolDisplayLocalOptions.IncludeConstantValue,
        kindOptions: SymbolDisplayKindOptions.IncludeTypeKeyword,
        miscellaneousOptions: SymbolDisplayMiscellaneousOptions.UseSpecialTypes |
                              SymbolDisplayMiscellaneousOptions.EscapeKeywordIdentifiers |
                              SymbolDisplayMiscellaneousOptions.UseErrorTypeSymbolName);

    static readonly SymbolDisplayFormat TypeFmt = new(
        globalNamespaceStyle: SymbolDisplayGlobalNamespaceStyle.Omitted,
        typeQualificationStyle: SymbolDisplayTypeQualificationStyle.NameAndContainingTypes,
        genericsOptions: SymbolDisplayGenericsOptions.IncludeTypeParameters,
        miscellaneousOptions: SymbolDisplayMiscellaneousOptions.UseSpecialTypes);

    static readonly SymbolDisplayFormat ParamFmt = new(
        globalNamespaceStyle: SymbolDisplayGlobalNamespaceStyle.Omitted,
        typeQualificationStyle: SymbolDisplayTypeQualificationStyle.NameAndContainingTypes,
        genericsOptions: SymbolDisplayGenericsOptions.IncludeTypeParameters,
        parameterOptions: SymbolDisplayParameterOptions.IncludeType | SymbolDisplayParameterOptions.IncludeName |
                          SymbolDisplayParameterOptions.IncludeDefaultValue | SymbolDisplayParameterOptions.IncludeParamsRefOut,
        miscellaneousOptions: SymbolDisplayMiscellaneousOptions.UseSpecialTypes |
                              SymbolDisplayMiscellaneousOptions.EscapeKeywordIdentifiers);

    (SyntaxTree tree, SemanticModel model) Analyze(string code, CodeProfile profile)
    {
        var tree = compiler.Parse(code, profile);
        var comp = compiler.ForAnalysis(tree, profile);
        return (tree, comp.GetSemanticModel(tree));
    }

    // ---------------------------------------------------------------- Diagnostics

    public List<DiagnosticDto> Diagnostics(string code, CodeProfile profile = CodeProfile.Program)
    {
        var tree = compiler.Parse(code, profile);
        var comp = compiler.ForAnalysis(tree, profile);
        return CompilerService.ToDtos(comp.GetDiagnostics(), tree);
    }

    // ---------------------------------------------------------------- Completion

    public CompletionListDto Complete(string code, int position, CodeProfile profile = CodeProfile.Program)
    {
        code ??= "";
        position = Math.Clamp(position, 0, code.Length);
        int wordStart = position;
        while (wordStart > 0 && IsIdent(code[wordStart - 1])) wordStart--;
        var empty = new CompletionListDto(wordStart, position, new());

        var (tree, model) = Analyze(code, profile);
        var root = tree.GetRoot();
        if (InCommentOrString(root, position)) return empty;

        // В конце файла (после последней инструкции) Roslyn не видит локальные переменные,
        // поэтому для поиска имен вставляем временный идентификатор на место курсора
        SemanticModel lookupModel = model;
        int lookupPos = wordStart;
        if (wordStart == position)
        {
            var patched = code[..position] + "__ph" + code[position..];
            lookupModel = Analyze(patched, profile).model;
        }

        var items = new Dictionary<string, (ISymbol sym, int count, string kind, string sort)>();

        // Пропускаем пробелы перед словом: "Console .Wr" тоже работает
        int k = wordStart - 1;
        while (k >= 0 && (code[k] == ' ' || code[k] == '\t')) k--;
        if (k >= 0 && code[k] == '.')
        {
            var dot = root.FindToken(k);
            if (!dot.IsKind(SyntaxKind.DotToken)) return empty; // например, дробное число "1."
            SyntaxNode left = dot.Parent switch
            {
                MemberAccessExpressionSyntax ma => ma.Expression,
                QualifiedNameSyntax q => q.Left,
                MemberBindingExpressionSyntax mb => mb.FirstAncestorOrSelf<ConditionalAccessExpressionSyntax>()?.Expression,
                _ => null
            };
            if (left == null) return empty;
            foreach (var s in MembersOf(model, left, position))
                Add(items, s, Popular.Contains(s.Name) ? "0" : "1");
        }
        else
        {
            // Не подсказываем, когда человек вводит имя новой переменной: "int |"
            var tok = root.FindToken(Math.Max(0, wordStart - 1));
            if (IsDeclarationNamePosition(tok, wordStart)) return empty;

            foreach (var s in lookupModel.LookupSymbols(lookupPos))
            {
                if (!Usable(s)) continue;
                string sort = s.Kind switch
                {
                    SymbolKind.Local or SymbolKind.Parameter or SymbolKind.RangeVariable => "0",
                    SymbolKind.Method when s is IMethodSymbol { MethodKind: MethodKind.LocalFunction } => "0",
                    SymbolKind.Field or SymbolKind.Property or SymbolKind.Method or SymbolKind.Event => "1",
                    SymbolKind.Namespace => "4",
                    _ => "3"
                };
                Add(items, s, sort);
            }
            foreach (var kw in Keywords)
                if (!items.ContainsKey(kw))
                    items[kw] = (null, 0, "keyword", "2");
        }

        var list = new List<CompletionItemDto>(items.Count);
        bool detailed = items.Count < 400;
        foreach (var (name, v) in items)
        {
            string detail = null, doc = null;
            if (v.sym != null)
            {
                bool isType = v.sym is ITypeSymbol || v.sym is INamespaceSymbol;
                if (detailed || !isType)
                {
                    detail = Display(v.sym, model, position);
                    if (v.count > 1) detail += $"  (+{v.count - 1} {Plural(v.count - 1, "перегрузка", "перегрузки", "перегрузок")})";
                    if (detailed) doc = Summary(v.sym);
                }
                else detail = v.sym.ContainingNamespace?.IsGlobalNamespace == false
                    ? v.sym.ContainingNamespace.ToDisplayString() : null;
            }
            list.Add(new CompletionItemDto(name, v.kind, detail, doc, v.sort + name.ToLowerInvariant(), name));
        }
        return new CompletionListDto(wordStart, position, list);
    }

    static void Add(Dictionary<string, (ISymbol sym, int count, string kind, string sort)> items, ISymbol s, string sort)
    {
        var name = s.Name;
        if (items.TryGetValue(name, out var existing))
        {
            // Перегрузки метода показываем одним пунктом
            if (existing.sym is IMethodSymbol && s is IMethodSymbol)
                items[name] = existing with { count = existing.count + 1 };
            return;
        }
        items[name] = (s, 1, KindOf(s), sort);
    }

    static IEnumerable<ISymbol> MembersOf(SemanticModel model, SyntaxNode left, int position)
    {
        var info = model.GetSymbolInfo(left);
        var sym = info.Symbol ?? info.CandidateSymbols.FirstOrDefault();

        if (sym is INamespaceSymbol ns)
            return model.LookupNamespacesAndTypes(position, ns).Where(Usable);

        if (sym is ITypeSymbol type && (left is TypeSyntax || left is IdentifierNameSyntax || left is MemberAccessExpressionSyntax)
            && model.GetTypeInfo(left).Type is not null && IsTypeReference(model, left))
        {
            return model.LookupStaticMembers(position, type).Where(Usable);
        }

        ITypeSymbol valueType = model.GetTypeInfo(left).Type;
        valueType ??= sym switch
        {
            ILocalSymbol l => l.Type,
            IParameterSymbol p => p.Type,
            IFieldSymbol f => f.Type,
            IPropertySymbol pr => pr.Type,
            IMethodSymbol mm => mm.ReturnType,
            _ => null
        };
        if (valueType == null || valueType.TypeKind == TypeKind.Error) return Enumerable.Empty<ISymbol>();

        return model.LookupSymbols(position, valueType, includeReducedExtensionMethods: true)
            .Where(s => Usable(s) && (!s.IsStatic || s is IMethodSymbol { MethodKind: MethodKind.ReducedExtension }))
            .Where(s => s is not ITypeSymbol);
    }

    static bool IsTypeReference(SemanticModel model, SyntaxNode node)
    {
        // "Console" или "Math" — это тип; "s" (переменная типа string) — значение
        var info = model.GetSymbolInfo(node);
        return info.Symbol is ITypeSymbol;
    }

    static bool Usable(ISymbol s)
    {
        if (!s.CanBeReferencedByName || string.IsNullOrWhiteSpace(s.Name)) return false;
        if (s.Name.StartsWith('<') || s.Name.StartsWith("__")) return false;
        if (s is IMethodSymbol m && m.MethodKind is not (MethodKind.Ordinary or MethodKind.ReducedExtension or MethodKind.LocalFunction or MethodKind.DelegateInvoke))
            return false;
        foreach (var a in s.GetAttributes())
        {
            if (a.AttributeClass?.Name == nameof(EditorBrowsableAttribute) &&
                a.ConstructorArguments.Length == 1 && a.ConstructorArguments[0].Value is int v &&
                v == (int)EditorBrowsableState.Never)
                return false;
            if (a.AttributeClass?.Name == nameof(ObsoleteAttribute)) return false;
        }
        return true;
    }

    static bool IsDeclarationNamePosition(SyntaxToken tokenBefore, int wordStart)
    {
        // "int x" / "string name" / "List<int> list" — сразу после типа в объявлении переменной
        if (tokenBefore.Span.End > wordStart) return false;
        var parent = tokenBefore.Parent;
        if (parent is PredefinedTypeSyntax or GenericNameSyntax or ArrayTypeSyntax or NullableTypeSyntax ||
            (parent is TypeArgumentListSyntax && tokenBefore.IsKind(SyntaxKind.GreaterThanToken)) ||
            (parent is ArrayRankSpecifierSyntax && tokenBefore.IsKind(SyntaxKind.CloseBracketToken)))
        {
            var decl = parent.FirstAncestorOrSelf<VariableDeclarationSyntax>();
            if (decl != null && decl.Type.Span.End == tokenBefore.Span.End) return true;
            if (parent.FirstAncestorOrSelf<ParameterSyntax>() is { } p && p.Type?.Span.End == tokenBefore.Span.End) return true;
        }
        if (tokenBefore.IsKind(SyntaxKind.ClassKeyword) || tokenBefore.IsKind(SyntaxKind.StructKeyword) ||
            tokenBefore.IsKind(SyntaxKind.InterfaceKeyword) || tokenBefore.IsKind(SyntaxKind.EnumKeyword) ||
            tokenBefore.IsKind(SyntaxKind.NamespaceKeyword) || tokenBefore.IsKind(SyntaxKind.RecordKeyword))
            return true;
        return false;
    }

    static bool InCommentOrString(SyntaxNode root, int position)
    {
        if (position == 0) return false;
        var trivia = root.FindTrivia(position - 1, findInsideTrivia: true);
        if (trivia.IsKind(SyntaxKind.SingleLineCommentTrivia) || trivia.IsKind(SyntaxKind.MultiLineCommentTrivia) ||
            trivia.IsKind(SyntaxKind.SingleLineDocumentationCommentTrivia))
        {
            if (trivia.Span.Contains(position - 1)) return true;
        }
        var tok = root.FindToken(position - 1);
        if (tok.Span.Contains(position - 1) || tok.Span.End == position)
        {
            if (tok.IsKind(SyntaxKind.StringLiteralToken) || tok.IsKind(SyntaxKind.CharacterLiteralToken) ||
                tok.IsKind(SyntaxKind.InterpolatedStringTextToken) || tok.IsKind(SyntaxKind.SingleLineRawStringLiteralToken) ||
                tok.IsKind(SyntaxKind.MultiLineRawStringLiteralToken))
            {
                // внутри строки (но не сразу после закрывающей кавычки)
                bool closed = tok.Text.Length >= 2 && tok.Text.EndsWith('"') && tok.Span.End == position;
                return !closed || tok.IsMissing;
            }
        }
        return false;
    }

    static bool IsIdent(char c) => char.IsLetterOrDigit(c) || c == '_';

    static string KindOf(ISymbol s) => s switch
    {
        IMethodSymbol { MethodKind: MethodKind.ReducedExtension } => "extension",
        IMethodSymbol => "method",
        IPropertySymbol => "property",
        IFieldSymbol { ContainingType.TypeKind: TypeKind.Enum } => "enumMember",
        IFieldSymbol { IsConst: true } => "constant",
        IFieldSymbol => "field",
        IEventSymbol => "event",
        ILocalSymbol { IsConst: true } => "constant",
        ILocalSymbol => "local",
        IParameterSymbol => "parameter",
        IRangeVariableSymbol => "local",
        INamespaceSymbol => "namespace",
        ITypeParameterSymbol => "typeParameter",
        INamedTypeSymbol t => t.TypeKind switch
        {
            TypeKind.Interface => "interface",
            TypeKind.Enum => "enum",
            TypeKind.Struct => "struct",
            TypeKind.Delegate => "delegate",
            _ => "class"
        },
        _ => "text"
    };

    static string KindRu(ISymbol s) => s switch
    {
        IMethodSymbol { MethodKind: MethodKind.ReducedExtension } => "метод расширения",
        IMethodSymbol { MethodKind: MethodKind.Constructor } => "конструктор",
        IMethodSymbol { MethodKind: MethodKind.LocalFunction } => "локальная функция",
        IMethodSymbol => "метод",
        IPropertySymbol => "свойство",
        IFieldSymbol { ContainingType.TypeKind: TypeKind.Enum } => "элемент перечисления",
        IFieldSymbol { IsConst: true } => "константа",
        IFieldSymbol => "поле",
        IEventSymbol => "событие",
        ILocalSymbol { IsConst: true } => "локальная константа",
        ILocalSymbol => "локальная переменная",
        IParameterSymbol => "параметр",
        IRangeVariableSymbol => "переменная запроса",
        INamespaceSymbol => "пространство имен",
        ITypeParameterSymbol => "параметр типа",
        INamedTypeSymbol t => t.TypeKind switch
        {
            TypeKind.Interface => "интерфейс",
            TypeKind.Enum => "перечисление",
            TypeKind.Struct => t.IsRecord ? "record struct" : "структура",
            TypeKind.Delegate => "делегат",
            _ => t.IsRecord ? "record" : "класс"
        },
        _ => ""
    };

    static string Plural(int n, string one, string few, string many)
    {
        n %= 100;
        if (n is >= 11 and <= 14) return many;
        return (n % 10) switch { 1 => one, 2 or 3 or 4 => few, _ => many };
    }

    static string Display(ISymbol s, SemanticModel model, int position)
    {
        try
        {
            if (s is INamespaceSymbol) return "namespace " + s.ToDisplayString();
            return s.ToMinimalDisplayString(model, Math.Min(position, model.SyntaxTree.Length), Fmt);
        }
        catch
        {
            return s.ToDisplayString(Fmt);
        }
    }

    // ---------------------------------------------------------------- Hover

    public HoverDto Hover(string code, int position, CodeProfile profile = CodeProfile.Program)
    {
        code ??= "";
        if (position < 0 || position > code.Length) return null;
        var (tree, model) = Analyze(code, profile);
        var root = tree.GetRoot();
        var token = root.FindToken(position);
        if (!token.Span.Contains(position) && position > 0)
        {
            var prev = root.FindToken(position - 1);
            if (prev.Span.End == position) token = prev;
        }
        if (token.IsKind(SyntaxKind.None) || token.Span.Length == 0) return null;

        ISymbol sym = null;
        ITypeSymbol typeOnly = null;
        var node = token.Parent;

        if (token.IsKind(SyntaxKind.IdentifierToken) && node is IdentifierNameSyntax { IsVar: true } varNode)
        {
            typeOnly = model.GetTypeInfo(varNode).Type;
        }
        else if (token.IsKind(SyntaxKind.NumericLiteralToken) || token.IsKind(SyntaxKind.StringLiteralToken) ||
                 token.IsKind(SyntaxKind.CharacterLiteralToken) || token.IsKind(SyntaxKind.TrueKeyword) ||
                 token.IsKind(SyntaxKind.FalseKeyword))
        {
            typeOnly = model.GetTypeInfo(node).Type;
        }
        else
        {
            // Объявление: имя переменной, метода, класса, параметра
            for (var n = node; n != null && sym == null; n = n.Parent)
            {
                if (n is StatementSyntax or MemberDeclarationSyntax && n is not (BaseTypeDeclarationSyntax or MethodDeclarationSyntax or PropertyDeclarationSyntax or LocalFunctionStatementSyntax or ForEachStatementSyntax))
                    break;
                var declared = model.GetDeclaredSymbol(n);
                if (declared != null && IdentifierOf(n) == token) sym = declared;
                if (n is ExpressionSyntax or ArgumentSyntax) break;
            }
            // Использование: имя в выражении
            for (var n = node; n != null && sym == null; n = n.Parent)
            {
                var info = model.GetSymbolInfo(n);
                sym = info.Symbol ?? info.CandidateSymbols.FirstOrDefault();
                if (n is StatementSyntax or MemberDeclarationSyntax) break;
            }
        }

        string md;
        if (sym != null)
        {
            var sig = Display(sym, model, position);
            var kind = KindRu(sym);
            var sb = new StringBuilder();
            sb.Append("```csharp\n").Append(sig).Append("\n```\n");
            if (kind.Length > 0) sb.Append('*').Append(kind).Append("*\n\n");
            var summary = Summary(sym);
            if (!string.IsNullOrEmpty(summary)) sb.Append(summary).Append("\n\n");
            if (sym is ILocalSymbol or IParameterSymbol or IFieldSymbol or IPropertySymbol)
            {
                var t = sym switch { ILocalSymbol l => l.Type, IParameterSymbol p => p.Type, IFieldSymbol f => f.Type, IPropertySymbol pr => pr.Type, _ => null };
                if (t != null && t.SpecialType == SpecialType.None && t.TypeKind != TypeKind.Error)
                {
                    var ts = Summary(t);
                    if (!string.IsNullOrEmpty(ts)) sb.Append("Тип `").Append(t.ToDisplayString(TypeFmt)).Append("`: ").Append(ts);
                }
            }
            md = sb.ToString();
        }
        else if (typeOnly != null && typeOnly.TypeKind != TypeKind.Error)
        {
            md = "```csharp\n" + typeOnly.ToDisplayString(TypeFmt) + "\n```\n*тип*\n\n" + (Summary(typeOnly) ?? "");
        }
        else return null;

        return new HoverDto(md.TrimEnd(), token.SpanStart, token.Span.End);
    }

    static SyntaxToken IdentifierOf(SyntaxNode n) => n switch
    {
        VariableDeclaratorSyntax v => v.Identifier,
        ParameterSyntax p => p.Identifier,
        MethodDeclarationSyntax m => m.Identifier,
        BaseTypeDeclarationSyntax t => t.Identifier,
        PropertyDeclarationSyntax pr => pr.Identifier,
        LocalFunctionStatementSyntax lf => lf.Identifier,
        ForEachStatementSyntax fe => fe.Identifier,
        SingleVariableDesignationSyntax sv => sv.Identifier,
        CatchDeclarationSyntax c => c.Identifier,
        DelegateDeclarationSyntax d => d.Identifier,
        EnumMemberDeclarationSyntax em => em.Identifier,
        ConstructorDeclarationSyntax ct => ct.Identifier,
        TypeParameterSyntax tp => tp.Identifier,
        _ => default
    };

    // ---------------------------------------------------------------- Signature help

    public SignatureHelpDto Signature(string code, int position, CodeProfile profile = CodeProfile.Program)
    {
        code ??= "";
        position = Math.Clamp(position, 0, code.Length);
        var (tree, model) = Analyze(code, profile);
        var root = tree.GetRoot();
        var token = root.FindToken(Math.Max(0, position - 1));

        var argList = token.Parent?.AncestorsAndSelf().OfType<ArgumentListSyntax>()
            .FirstOrDefault(a => a.OpenParenToken.Span.End <= position &&
                                 (a.CloseParenToken.IsMissing || position <= a.CloseParenToken.SpanStart));
        if (argList == null) return null;

        List<IMethodSymbol> methods;
        IMethodSymbol chosen = null;
        switch (argList.Parent)
        {
            case InvocationExpressionSyntax inv:
                methods = model.GetMemberGroup(inv.Expression).OfType<IMethodSymbol>().ToList();
                chosen = model.GetSymbolInfo(inv).Symbol as IMethodSymbol;
                break;
            case BaseObjectCreationExpressionSyntax oc:
                var t = model.GetTypeInfo(oc).Type as INamedTypeSymbol;
                methods = t?.InstanceConstructors.Where(c => model.IsAccessible(position, c)).ToList() ?? new();
                chosen = model.GetSymbolInfo(oc).Symbol as IMethodSymbol;
                break;
            default:
                return null;
        }
        if (methods.Count == 0) return null;
        var argTypes = argList.Arguments.Select(a => model.GetTypeInfo(a.Expression).Type).ToList();
        methods = methods.Where(m => Usable(m) || m.MethodKind == MethodKind.Constructor)
            .OrderBy(m => m.Parameters.Length)
            .ThenByDescending(m => Preference(m))
            .ToList();
        if (methods.Count == 0) return null;

        int activeParam = argList.Arguments.GetSeparators().Count(s => s.SpanStart < position);
        int active = chosen != null ? methods.FindIndex(m => SymbolEqualityComparer.Default.Equals(m, chosen)) : -1;
        if (active < 0)
        {
            var best = methods
                .Where(m => m.Parameters.Length > activeParam || m.Parameters.Any(p => p.IsParams))
                .OrderByDescending(m => ExactMatches(m, argTypes))
                .ThenBy(m => m.Parameters.Length)
                .ThenByDescending(m => Preference(m))
                .FirstOrDefault();
            active = best == null ? 0 : methods.IndexOf(best);
        }

        var sigs = methods.Take(40).Select(m => BuildSignature(m, model, position)).ToList();
        return new SignatureHelpDto(sigs, Math.Min(active, sigs.Count - 1), activeParam);
    }

    static int ExactMatches(IMethodSymbol m, List<ITypeSymbol> argTypes)
    {
        int score = 0;
        for (int i = 0; i < Math.Min(m.Parameters.Length, argTypes.Count); i++)
        {
            var t = argTypes[i];
            if (t != null && t.TypeKind != TypeKind.Error && SymbolEqualityComparer.Default.Equals(t, m.Parameters[i].Type))
                score++;
        }
        return score;
    }

    // Самые частые типы новичка выше: string, int, double
    static int Preference(IMethodSymbol m)
    {
        if (m.Parameters.Length == 0) return 0;
        return m.Parameters[0].Type.SpecialType switch
        {
            SpecialType.System_String => 4,
            SpecialType.System_Int32 => 3,
            SpecialType.System_Double => 2,
            SpecialType.System_Object => 1,
            _ => 0
        };
    }

    static SignatureDto BuildSignature(IMethodSymbol m, SemanticModel model, int position)
    {
        var sb = new StringBuilder();
        var ps = new List<SignatureParamDto>();
        int pos = Math.Min(position, model.SyntaxTree.Length);
        if (m.MethodKind == MethodKind.Constructor)
            sb.Append("new ").Append(m.ContainingType.ToMinimalDisplayString(model, pos, TypeFmt));
        else
        {
            sb.Append(m.ReturnsVoid ? "void" : m.ReturnType.ToMinimalDisplayString(model, pos, TypeFmt)).Append(' ');
            if (m.ContainingType != null && m.MethodKind != MethodKind.LocalFunction)
                sb.Append(m.ContainingType.ToMinimalDisplayString(model, pos, TypeFmt)).Append('.');
            sb.Append(m.Name);
            if (m.IsGenericMethod)
                sb.Append('<').Append(string.Join(", ", m.TypeArguments.Select(a => a.ToMinimalDisplayString(model, pos, TypeFmt)))).Append('>');
        }
        sb.Append('(');
        var docXml = DocXml(m);
        for (int i = 0; i < m.Parameters.Length; i++)
        {
            if (i > 0) sb.Append(", ");
            var p = m.Parameters[i];
            int start = sb.Length;
            sb.Append(p.ToMinimalDisplayString(model, pos, ParamFmt));
            ps.Add(new SignatureParamDto(start, sb.Length, ParamDoc(docXml, p.Name)));
        }
        sb.Append(')');
        return new SignatureDto(sb.ToString(), Summary(m), ps);
    }

    // ---------------------------------------------------------------- XML docs

    static XElement DocXml(ISymbol s)
    {
        try
        {
            if (s is IMethodSymbol { ReducedFrom: not null } rm) s = rm.ReducedFrom;
            s = s.OriginalDefinition;
            var xml = s.GetDocumentationCommentXml(expandIncludes: true);
            if (string.IsNullOrWhiteSpace(xml)) return null;
            return XElement.Parse(xml, LoadOptions.PreserveWhitespace);
        }
        catch { return null; }
    }

    static string Summary(ISymbol s)
    {
        var x = DocXml(s);
        var summary = x?.Element("summary");
        return summary == null ? null : Render(summary);
    }

    static string ParamDoc(XElement doc, string name)
    {
        var p = doc?.Elements("param").FirstOrDefault(e => (string)e.Attribute("name") == name);
        return p == null ? null : Render(p);
    }

    static string Render(XElement e)
    {
        var sb = new StringBuilder();
        foreach (var n in e.Nodes())
        {
            if (n is XText t) sb.Append(t.Value);
            else if (n is XElement el)
            {
                switch (el.Name.LocalName)
                {
                    case "see":
                    case "seealso":
                        var cref = (string)el.Attribute("cref") ?? (string)el.Attribute("langword") ?? (string)el.Attribute("href") ?? "";
                        var label = el.Value;
                        if (string.IsNullOrEmpty(label))
                        {
                            label = cref.Length > 2 && cref[1] == ':' ? cref[2..] : cref;
                            int paren = label.IndexOf('(');
                            if (paren > 0) label = label[..paren];
                            label = label.Split('.').Last().Split('`')[0];
                        }
                        sb.Append('`').Append(label).Append('`');
                        break;
                    case "paramref":
                    case "typeparamref":
                        sb.Append('`').Append((string)el.Attribute("name")).Append('`');
                        break;
                    case "c":
                        sb.Append('`').Append(el.Value).Append('`');
                        break;
                    case "para":
                        sb.Append("\n\n").Append(Render(el)).Append("\n\n");
                        break;
                    default:
                        sb.Append(Render(el));
                        break;
                }
            }
        }
        var s = System.Text.RegularExpressions.Regex.Replace(sb.ToString(), @"[ \t\r\n]+", " ").Trim();
        return s;
    }
}
