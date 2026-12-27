/** Names one template version, such as `invoice` / `wise-web` / `0001`. */
export interface TemplateId {
  readonly documentType: string;
  readonly name: string;
  readonly version: string;
}
