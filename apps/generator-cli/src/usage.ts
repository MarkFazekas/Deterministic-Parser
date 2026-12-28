import { CliError, exitCodes } from './cli-error';

/** What `help` prints. */
export const usage = `Usage: npm run -s cli -- <command>

Commands:
  list                   List the available templates, one per line
  schema <template>      Print the input schema of a template as JSON Schema
  validate <file>        Check a JSON file and print every problem, one per line
  validate <file> --json Print the problems as JSON to the standard output
  fill <file>            Fill the template named in a JSON file and print the HTML document
  render <file> <pdf>    Fill the template named in a JSON file and write the PDF
  render <file> <pdf> --original-fonts
                         Use an original font, such as Arial, if it is installed
  serve                  Make PDFs for the web page until you press Ctrl+C
    --port <number>      Listen on another port than 4280
    --host <address>     Listen on another address than 127.0.0.1, for other machines
    --origin <address>   Also answer the web page at this address; can be repeated
  help                   Show this help

Exit codes:
  ${String(exitCodes.success)}  Success
  ${String(exitCodes.usageError)}  Wrong command, or a file or an address that cannot be used
  ${String(exitCodes.invalidInput)}  Invalid input, also a file that is too long, not JSON or not in UTF-8
  ${String(exitCodes.renderingFailure)}  The PDF could not be made
  ${String(exitCodes.unknownTemplate)}  Unknown template`;

/** Ends a command that was written in a wrong way, and shows how to write it. */
export function usageError(message: string): CliError {
  return new CliError(exitCodes.usageError, `${message}\n\n${usage}`);
}
