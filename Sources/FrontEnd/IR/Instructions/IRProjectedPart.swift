import Archivist

/// Accesses one of the places projected by a subscript yielding multiple projections.
///
///     projected_part <whole : place> at <part : int> as <access : effect> <target : type>
///
/// `whole` is (an access on) the result of a `project` instruction applying a subscript whose
/// output is a tuple of remote types, such as `{inout Int, let Bool}`. The instruction defines
/// the place of the `part`-th projectee, whose type is `target` and whose capabilities are given
/// by `access`.
///
/// The instruction extends the lifetime of `whole`, meaning that a projection yielding multiple
/// places ends after the last use of any of its parts.
@Archivable
public struct IRProjectedPart: Instruction {

  /// The operands of the instruction.
  public let operands: [IRValue]

  /// The region of the code corresponding to this instruction.
  public let anchor: Anchor

  /// The position of the part in the list of projectees.
  public let part: Int

  /// The capabilities of the part.
  public let access: AccessEffect

  /// The type of the part.
  public let target: AnyTypeIdentity

  /// Creates an instance with the given properties.
  public init(
    whole: IRValue, part: Int, access: AccessEffect, target: AnyTypeIdentity, anchor: Anchor
  ) {
    self.operands = [whole]
    self.anchor = anchor
    self.part = part
    self.access = access
    self.target = target
  }

  /// Creates a copy of `other`, substituting its properties with `properties`.
  public init(_ other: Self, substituting properties: IRSubstitutionTable) {
    self.operands = [properties[other.whole]]
    self.anchor = properties.anchor(other)
    self.part = other.part
    self.access = other.access
    self.target = other.target
  }

  /// The place of the multi-projection from which a part is extracted.
  public var whole: IRValue {
    operands[0]
  }

  /// The type of the instruction's result.
  public var type: IRType {
    .place(target)
  }

  /// `true`.
  public var isExtendingOperandLifetimes: Bool {
    true
  }

}

extension IRProjectedPart: Showable {

  /// Returns a textual representation of `self` using `printer`.
  public func show(using printer: inout TreePrinter) -> String {
    "projected_part \(printer.show(whole)) at \(part) as \(access) \(printer.show(target))"
  }

}
