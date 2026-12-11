import Archivist

/// Projects a value out of the current function.
///
/// This instruction is only about control flow. Return values are stored in the return registers
/// before control flow leaves the function.
///
/// Refined IR requires that the return register of the function be definitely initialized before
/// `return` is executed.
@Archivable
public struct IRYield: Instruction {

  /// The operands of the instruction.
  public let operands: [IRValue]

  /// The region of the code corresponding to this instruction.
  public let anchor: Anchor

  /// Creates an instance with the given properties.
  public init(projectee: IRValue, anchor: Anchor) {
    self.operands = [projectee]
    self.anchor = anchor
  }

  /// Creates an instance projecting each of `projectees`, which is not empty, in order.
  ///
  /// An instruction with more than one operand occurs in a subscript yielding multiple places,
  /// whose output is a tuple of remote types.
  public init(projectees: [IRValue], anchor: Anchor) {
    precondition(!projectees.isEmpty)
    self.operands = projectees
    self.anchor = anchor
  }

  /// Creates a copy of `other`, substituting its properties with `properties`.
  public init(_ other: Self, substituting properties: IRSubstitutionTable) {
    self.operands = other.operands.map({ (o) in properties[o] })
    self.anchor = properties.anchor(other)
  }

  /// The value being projected, or the first of the values being projected.
  public var projectee: IRValue {
    operands[0]
  }

  /// The values being projected.
  public var projectees: [IRValue] {
    operands
  }

}

extension IRYield: Showable {

  /// Returns a textual representation of `self` using `printer`.
  public func show(using printer: inout TreePrinter) -> String {
    "yield \(printer.show(projectees))"
  }

}
