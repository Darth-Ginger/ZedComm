if isClient() or isServer() then return end

require "TimedActions/ISOpenCloseLid"
require "ZedComm/Devices/ContainerSensors"

local Sensors = ZedComm.ContainerSensors
local Contact = ZedComm.DoorContact
local complete = ISOpenCloseLid.complete

function ISOpenCloseLid:complete()
    local barrel = self.barrel
    local fixture, id = Contact.fixtureForHost(barrel)
    local registry = ZedComm.Registry and ZedComm.Registry.instance
    local piece = id and registry and registry.network.pieces[id]
    if not piece or piece.definitionId ~= Sensors.FLUID then return complete(self) end

    local square = self.square
    local objects = square:getObjects()
    local before = {}
    for i = 0, objects:size() - 1 do before[objects:get(i)] = true end
    -- Vanilla swaps the host object to change the lid and copies the liquid separately.
    barrel:getModData().zedcommContact = nil
    local ok, result = pcall(complete, self)

    local replacement
    for i = 0, objects:size() - 1 do
        local object = objects:get(i)
        if object == barrel then
            replacement = barrel
            break
        end
        local sprite = not before[object] and object:getSprite()
        if sprite and sprite:getName() == self.sprite and Contact.profiles[Sensors.FLUID].canFit(object) then
            replacement = object
        end
    end
    if replacement then
        replacement:getModData().zedcommContact = id
    else
        registry:removePiece(id)
        fixture:getModData().zedcomm = nil
        square:transmitRemoveItemFromSquare(fixture)
    end

    if not ok then error(result, 0) end
    return result
end
