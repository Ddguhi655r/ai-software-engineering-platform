// Reads source code from stdin, parses it with @babel/parser (a real
// AST parser - never regex), and writes a normalized JSON diagnostic
// to stdout. Used by ai_core.verification.parsers.javascript_parser.
const parser = require("@babel/parser");

let source = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", (chunk) => { source += chunk; });
process.stdin.on("end", () => {
  const result = {
    syntax_valid: true,
    errors: [],
    imports: [],
    local_imports: [],
    exports: [],
    functions: [],
    classes: [],
    calls: [],
  };

  try {
    const ast = parser.parse(source, {
      sourceType: "module",
      plugins: ["jsx", "typescript"],
      errorRecovery: true,
    });

    if (ast.errors && ast.errors.length) {
      result.syntax_valid = false;
      for (const err of ast.errors) {
        result.errors.push({
          line: err.loc ? err.loc.line : null,
          column: err.loc ? err.loc.column : null,
          message: err.message || String(err),
        });
      }
    }

    walk(ast.program, result);
  } catch (err) {
    result.syntax_valid = false;
    result.errors.push({
      line: err.loc ? err.loc.line : null,
      column: err.loc ? err.loc.column : null,
      message: err.message || String(err),
    });
  }

  process.stdout.write(JSON.stringify(result));
});

function walk(node, result) {
  if (!node || typeof node.type !== "string") return;

  switch (node.type) {
    case "ImportDeclaration": {
      const source = node.source.value;
      const isLocal = source.startsWith(".") || source.startsWith("/");
      for (const spec of node.specifiers) {
        const imported =
          spec.type === "ImportDefaultSpecifier" ? "default" :
          spec.type === "ImportNamespaceSpecifier" ? "*" :
          (spec.imported && spec.imported.name) || spec.local.name;
        const entry = {
          source,
          imported,
          local: spec.local.name,
          line: node.loc ? node.loc.start.line : null,
        };
        if (isLocal) result.local_imports.push(entry);
        else result.imports.push(source.split("/")[0]);
      }
      break;
    }
    case "ExportDefaultDeclaration":
      result.exports.push("default");
      break;
    case "ExportNamedDeclaration":
      if (node.declaration && node.declaration.id) {
        result.exports.push(node.declaration.id.name);
      }
      for (const spec of node.specifiers || []) {
        result.exports.push(spec.exported.name);
      }
      break;
    case "FunctionDeclaration":
      if (node.id) result.functions.push({ name: node.id.name, line: node.loc.start.line });
      break;
    case "ClassDeclaration":
      if (node.id) {
        result.classes.push({
          name: node.id.name,
          superClass: node.superClass ? (node.superClass.name || null) : null,
          line: node.loc.start.line,
        });
      }
      break;
    case "CallExpression": {
      let callee = null;
      if (node.callee.type === "Identifier") callee = node.callee.name;
      else if (node.callee.type === "MemberExpression" && node.callee.property) {
        callee = node.callee.property.name;
      }
      if (callee) {
        result.calls.push({ callee, line: node.loc ? node.loc.start.line : null });
      }
      break;
    }
  }

  for (const key in node) {
    if (key === "loc" || key === "start" || key === "end" || key === "range") continue;
    const child = node[key];
    if (Array.isArray(child)) {
      for (const c of child) walk(c, result);
    } else if (child && typeof child.type === "string") {
      walk(child, result);
    }
  }
}
